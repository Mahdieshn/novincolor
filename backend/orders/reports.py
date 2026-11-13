"""Sales report for the admin: pick a date range and a scope, get a printable A4 report."""

import datetime
import re
from collections import OrderedDict

from django import forms
from django.utils import timezone

from catalog.models import Brand, Category, Product

from .invoice import TEHRAN, fa_digits, fa_money, gregorian_to_jalali, jalali_date, jalali_time, jalali_to_gregorian
from .models import Order, OrderItem

_EN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

SCOPE_CHOICES = [
    ("all", "همه سفارش‌ها"),
    ("category", "یک دسته‌بندی"),
    ("product", "یک محصول"),
    ("brand", "یک برند"),
]
STATUS_CHOICES = [
    ("sold", "فقط سفارش‌های پرداخت‌شده (و ارسال‌شده)"),
    ("all", "همه، حتی پرداخت‌نشده و لغوشده"),
]


class JalaliOrIsoDateField(forms.Field):
    """Accepts 1405/08/14 (Jalali, Persian or Latin digits) or 2026-11-05 (Gregorian)."""

    default_error_messages = {"invalid": "تاریخ را به شکل ۱۴۰۵/۰۸/۱۴ وارد کنید."}

    def to_python(self, value):
        if not value:
            return None
        parts = re.split(r"[/\-.]", str(value).translate(_EN_DIGITS).strip())
        try:
            y, m, d = (int(p) for p in parts)
            if len(parts) != 3 or not (1 <= m <= 12 and 1 <= d <= 31):
                raise ValueError
            if y < 1700:
                y, m, d = jalali_to_gregorian(y, m, d)
            return datetime.date(y, m, d)
        except (ValueError, TypeError):
            raise forms.ValidationError(self.error_messages["invalid"], code="invalid")


class ReportForm(forms.Form):
    date_from = JalaliOrIsoDateField(label="از تاریخ", required=True)
    date_to = JalaliOrIsoDateField(label="تا تاریخ", required=True)
    scope = forms.ChoiceField(label="گزارش از", choices=SCOPE_CHOICES, initial="all")
    category = forms.ModelChoiceField(Category.objects.all(), label="دسته‌بندی", required=False)
    product = forms.ModelChoiceField(Product.objects.order_by("name"), label="محصول", required=False)
    brand = forms.ModelChoiceField(Brand.objects.all(), label="برند", required=False)
    status = forms.ChoiceField(label="وضعیت سفارش‌ها", choices=STATUS_CHOICES, initial="sold")

    def clean(self):
        data = super().clean()
        start, end = data.get("date_from"), data.get("date_to")
        if start and end and start > end:
            self.add_error("date_to", "تاریخ پایان باید بعد از تاریخ شروع باشد.")
        scope = data.get("scope")
        if scope in ("category", "product", "brand") and not data.get(scope):
            self.add_error(scope, "یک مورد را انتخاب کنید.")
        return data


def _day_start(day):
    return datetime.datetime.combine(day, datetime.time.min, tzinfo=TEHRAN)


def build_report(cleaned):
    """Return the context for the report template. Only the items that match the scope are counted."""
    start, end = cleaned["date_from"], cleaned["date_to"]
    items = OrderItem.objects.filter(
        order__created_at__gte=_day_start(start),
        order__created_at__lt=_day_start(end + datetime.timedelta(days=1)),
    ).select_related("order")
    if cleaned["status"] == "sold":
        items = items.exclude(order__status__in=[Order.Status.CANCELLED, Order.Status.PENDING_PAYMENT])

    scope = cleaned["scope"]
    scope_title = "همه سفارش‌ها"
    if scope == "category":
        items = items.filter(product__categories=cleaned["category"])
        scope_title = f"دسته‌بندی: {cleaned['category'].name}"
    elif scope == "product":
        items = items.filter(product=cleaned["product"])
        scope_title = f"محصول: {cleaned['product'].name}"
    elif scope == "brand":
        items = items.filter(product__brand=cleaned["brand"])
        scope_title = f"برند: {cleaned['brand'].name}"

    products = OrderedDict()
    orders = OrderedDict()
    seen = set()  # an item can match twice through a many-to-many join
    for item in items.order_by("-order__created_at", "-order_id", "id"):
        if item.pk in seen:
            continue
        seen.add(item.pk)
        key = item.product_id or f"n:{item.name}"
        row = products.setdefault(key, {"name": item.name, "qty": 0, "amount": 0})
        row["qty"] += item.quantity
        row["amount"] += item.line_total
        order = item.order
        entry = orders.setdefault(order.pk, {"order": order, "qty": 0, "amount": 0})
        entry["qty"] += item.quantity
        entry["amount"] += item.line_total

    product_rows = sorted(products.values(), key=lambda r: -r["amount"])
    order_rows = [
        {
            "index": fa_digits(i),
            "code": e["order"].public_id,
            "date": jalali_date(e["order"].created_at),
            "customer": f"{e['order'].first_name} {e['order'].last_name}",
            "status": e["order"].status_label,
            "qty": fa_digits(e["qty"]),
            "amount": fa_money(e["amount"]),
        }
        for i, e in enumerate(orders.values(), start=1)
    ]
    total_qty = sum(r["qty"] for r in product_rows)
    total_amount = sum(r["amount"] for r in product_rows)

    def jd(day):
        return fa_digits("{}/{:02d}/{:02d}".format(*gregorian_to_jalali(day.year, day.month, day.day)))

    now = timezone.now()
    return {
        "scope_title": scope_title,
        "status_title": dict(STATUS_CHOICES)[cleaned["status"]],
        "range_from": jd(start),
        "range_to": jd(end),
        "generated": f"{jalali_date(now)} · {jalali_time(now)}",
        "product_rows": [
            {"index": fa_digits(i), "name": r["name"], "qty": fa_digits(r["qty"]), "amount": fa_money(r["amount"])}
            for i, r in enumerate(product_rows, start=1)
        ],
        "order_rows": order_rows,
        "order_count": fa_digits(len(order_rows)),
        "total_qty": fa_digits(total_qty),
        "total_amount": fa_money(total_amount),
    }
