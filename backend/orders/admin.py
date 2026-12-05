import csv

from django.contrib import admin, messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .checkout import advance_order, cancel_order
from .invoice import fa_digits, fa_money, jalali_date, jalali_time
from .models import Order, OrderItem, Payment
from .reports import ReportForm, build_report

# Printed on every invoice. Same facts as frontend/app/content/site.ts.
SHOP = {
    "name": "نوین‌کالر",
    "tagline": "novincolor.com",
    "phone": "۰۲۱-۴۶۸۳۲۱۰۹",
    "email": "info@novincolor.com",
    "telegram": "t.me/novin_color",
    "address": "شهر قدس، خیابان مفتح شمالی، خیابان گلستان، پلاک ۷۸، طبقه همکف",
}

# A spreadsheet runs a cell as a formula if it starts with one of these.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(_FORMULA_START) else text


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    fields = ["name", "product", "unit_price", "quantity"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    fields = ["gateway", "amount", "status", "reference", "created_at", "verified_at"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Read-only list of payment attempts. Filter on "نیاز به بازگشت وجه" to find money that must be refunded by hand."""

    list_display = ["id", "order", "gateway", "amount", "status", "needs_refund", "reference", "created_at"]
    list_filter = ["needs_refund", "status", "gateway"]
    search_fields = ["reference", "order__number", "order__public_id", "order__phone"]
    readonly_fields = [f.name for f in Payment._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["number", "public_id", "status", "first_name", "last_name", "phone", "total", "created_at", "invoice_link"]
    list_filter = ["status", "created_at"]
    search_fields = ["number", "public_id", "phone", "last_name", "payment_reference", "=legacy_id"]
    date_hierarchy = "created_at"
    inlines = [OrderItemInline, PaymentInline]
    # Money, identity and status are history: status changes go through the actions below so stock and
    # the allowed order of steps are respected. Staff can still correct the shipping details and note.
    readonly_fields = [
        "number", "public_id", "status", "user", "subtotal", "shipping_cost", "total", "payment_gateway",
        "payment_reference", "paid_at", "created_at", "updated_at", "legacy_id", "legacy_details",
    ]
    actions = ["mark_processing", "mark_shipped", "cancel_unpaid", "export_csv"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="فاکتور")
    def invoice_link(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">فاکتور</a>', reverse("admin:orders_order_invoice", args=[obj.pk]))

    def get_urls(self):
        custom = [
            path("report/", self.admin_site.admin_view(self.report_view), name="orders_order_report"),
            path("<int:pk>/invoice/", self.admin_site.admin_view(self.invoice_view), name="orders_order_invoice"),
        ]
        return custom + super().get_urls()

    def report_view(self, request):
        """Pick a date range and a scope (all / category / product / brand); the result is a printable A4 report."""
        if not self.has_view_permission(request):
            raise Http404
        form = ReportForm(request.GET if "go" in request.GET else None)
        if form.is_bound and form.is_valid():
            context = {"r": build_report(form.cleaned_data), "shop": SHOP, "back_url": request.path}
            return TemplateResponse(request, "orders/report.html", context)
        context = {**self.admin_site.each_context(request), "title": "گزارش فروش", "form": form, "opts": self.opts}
        return TemplateResponse(request, "orders/report_form.html", context)

    def invoice_view(self, request, pk):
        """A5 invoice for printing or saving as PDF from the browser. The customer-facing code is
        `public_id`; the internal `number` is deliberately not printed."""
        if not self.has_view_permission(request):
            raise Http404
        order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
        rows = [
            {
                "index": fa_digits(i),
                "name": item.name,
                "quantity": fa_digits(item.quantity),
                "unit_price": fa_money(item.unit_price),
                "line_total": fa_money(item.line_total),
            }
            for i, item in enumerate(order.items.all(), start=1)
        ]
        if order.status == Order.Status.CANCELLED:
            stamp, stamp_class = "لغوشده", "cancelled"
        elif order.status == Order.Status.PENDING_PAYMENT:
            stamp, stamp_class = "پرداخت‌نشده", "unpaid"
        else:
            stamp, stamp_class = "پرداخت‌شده", "paid"
        context = {
            **self.admin_site.each_context(request),
            "order": order,
            "shop": SHOP,
            "code": order.public_id,
            "date": jalali_date(order.created_at),
            "time": jalali_time(order.created_at),
            "phone": fa_digits(order.phone),
            "recipient_name": f"{order.recipient_first_name} {order.recipient_last_name}".strip() if order.has_other_recipient else "",
            "recipient_phone": fa_digits(order.recipient_phone),
            "postal": fa_digits(order.postal_code),
            "payment_ref": order.payment_reference,
            "rows": rows,
            "subtotal": fa_money(order.subtotal),
            "stamp": stamp,
            "stamp_class": stamp_class,
            "back_url": reverse("admin:orders_order_change", args=[order.pk]),
        }
        return TemplateResponse(request, "orders/invoice.html", context)

    def _advance(self, request, queryset, target):
        done = 0
        for order in queryset:
            try:
                advance_order(order, target)
                done += 1
            except ValueError:
                self.message_user(
                    request,
                    f"{order.number}: از وضعیت «{order.status_label}» نمی‌شود به «{Order.Status(target).label}» رفت.",
                    messages.WARNING,
                )
        if done:
            self.message_user(request, f"{done} سفارش به «{Order.Status(target).label}» تغییر کرد.")

    @admin.action(description="تغییر وضعیت به «در حال آماده‌سازی»")
    def mark_processing(self, request, queryset):
        self._advance(request, queryset, Order.Status.PROCESSING)

    @admin.action(description="تغییر وضعیت به «ارسال‌شده»")
    def mark_shipped(self, request, queryset):
        self._advance(request, queryset, Order.Status.SHIPPED)

    @admin.action(description="لغو سفارش‌های پرداخت‌نشده و بازگرداندن موجودی")
    def cancel_unpaid(self, request, queryset):
        done = 0
        for order in queryset:
            try:
                cancel_order(order)
                done += 1
            except ValueError:
                self.message_user(request, f"{order.number}: فقط سفارش در انتظار پرداخت قابل لغو است.", messages.WARNING)
        if done:
            self.message_user(request, f"{done} سفارش لغو شد.")

    @admin.action(description="خروجی CSV از سفارش‌های انتخاب‌شده")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="orders-{timezone.localdate()}.csv"'
        response.write("﻿")  # BOM so Excel reads Persian correctly
        writer = csv.writer(response)
        writer.writerow(
            ["شماره", "تاریخ (UTC)", "وضعیت", "نام", "نام خانوادگی", "موبایل", "استان", "شهر", "نشانی",
             "کد پستی", "اقلام", "جمع اقلام", "ارسال", "مبلغ نهایی", "درگاه", "شماره پیگیری"]
        )
        for order in queryset.prefetch_related("items"):
            items = " | ".join(f"{i.name} × {i.quantity}" for i in order.items.all())
            row = [
                order.number, order.created_at.strftime("%Y-%m-%d %H:%M"), order.status_label, order.first_name,
                order.last_name, order.phone, order.province, order.city, order.address, order.postal_code, items,
                order.subtotal, order.shipping_cost, order.total, order.payment_gateway, order.payment_reference,
            ]
            writer.writerow([_cell(v) for v in row])
        return response
