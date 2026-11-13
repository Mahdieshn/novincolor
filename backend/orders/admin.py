import csv

from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils import timezone

from .checkout import advance_order, cancel_order
from .models import Order, OrderItem, Payment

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
    list_display = ["number", "public_id", "status", "first_name", "last_name", "phone", "total", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["number", "public_id", "phone", "last_name", "payment_reference"]
    date_hierarchy = "created_at"
    inlines = [OrderItemInline, PaymentInline]
    # Money, identity and status are history: status changes go through the actions below so stock and
    # the allowed order of steps are respected. Staff can still correct the shipping details and note.
    readonly_fields = [
        "number", "public_id", "status", "user", "subtotal", "shipping_cost", "total", "payment_gateway",
        "payment_reference", "paid_at", "created_at", "updated_at",
    ]
    actions = ["mark_processing", "mark_shipped", "cancel_unpaid", "export_csv"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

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
