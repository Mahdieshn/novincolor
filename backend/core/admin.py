from django.contrib import admin

from .models import City, Province


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ["name", "cities_count"]
    search_fields = ["name"]

    @admin.display(description="تعداد شهرها")
    def cities_count(self, obj):
        return obj.cities.count()


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ["name", "province"]
    list_filter = ["province"]
    search_fields = ["name"]
    list_select_related = ["province"]


# ---- Dashboard -------------------------------------------------------------------------------------------------
# The admin home shows shop numbers above the usual app list. Wrapping `index` keeps Django's own view and
# permission checks; we only add context.
from django.db.models import Sum  # noqa: E402
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

admin.site.site_header = "مدیریت نوین‌کالر"
admin.site.site_title = "مدیریت نوین‌کالر"
admin.site.index_title = "داشبورد"

LOW_STOCK = 5
_SOLD = ("paid", "processing", "shipped")  # statuses that count as money received


def _dashboard(request):
    from accounts.models import User
    from catalog.models import Product
    from orders.invoice import fa_digits, fa_money
    from orders.models import Order, Payment

    if not request.user.has_perm("orders.view_order"):
        return {}

    today = timezone.localdate()
    sold = Order.objects.filter(status__in=_SOLD)
    today_sold = sold.filter(paid_at__date=today)
    month_sold = sold.filter(paid_at__year=today.year, paid_at__month=today.month)
    orders_url = reverse("admin:orders_order_changelist")

    def total(qs):
        return fa_money(qs.aggregate(s=Sum("total"))["s"] or 0)

    waiting = Order.objects.filter(status=Order.Status.PAID).count()
    refunds = Payment.objects.filter(needs_refund=True).count()
    low = Product.objects.filter(status=Product.Status.ACTIVE, stock__lte=LOW_STOCK)

    stats = [
        {"label": "فروش امروز", "value": total(today_sold), "unit": "تومان", "hint": f"{fa_digits(today_sold.count())} سفارش پرداخت‌شده", "tone": "ok"},
        {"label": "فروش این ماه (میلادی)", "value": total(month_sold), "unit": "تومان", "hint": f"{fa_digits(month_sold.count())} سفارش"},
        {"label": "آمادهٔ پردازش", "value": fa_digits(waiting), "unit": "سفارش", "hint": "پرداخت‌شده و منتظر آماده‌سازی",
         "url": f"{orders_url}?status__exact=paid", "tone": "warn" if waiting else ""},
        {"label": "در انتظار پرداخت", "value": fa_digits(Order.objects.filter(status=Order.Status.PENDING_PAYMENT).count()), "unit": "سفارش",
         "url": f"{orders_url}?status__exact=pending_payment"},
        {"label": "نیاز به بازگشت وجه", "value": fa_digits(refunds), "unit": "پرداخت", "hint": "باید دستی برگردانده شود",
         "url": f"{reverse('admin:orders_payment_changelist')}?needs_refund__exact=1", "tone": "danger" if refunds else ""},
        {"label": "موجودی کم", "value": fa_digits(low.count()), "unit": "محصول", "hint": f"{fa_digits(LOW_STOCK)} عدد یا کمتر", "tone": "warn" if low.exists() else ""},
        {"label": "مشتری‌ها", "value": fa_digits(User.objects.filter(is_staff=False).count()), "unit": "نفر"},
    ]
    return {
        "stats": stats,
        "recent_orders": [
            {"pk": o.pk, "number": o.number, "public_id": o.public_id, "first_name": o.first_name, "last_name": o.last_name,
             "status": o.status, "status_label": o.status_label, "total_text": fa_money(o.total), "created_at": o.created_at}
            for o in Order.objects.order_by("-created_at", "-id")[:8]
        ],
        "low_stock": low.order_by("stock", "name")[:8],
    }


_original_index = admin.site.index


def _index(request, extra_context=None):
    return _original_index(request, {**_dashboard(request), **(extra_context or {})})


admin.site.index = _index
