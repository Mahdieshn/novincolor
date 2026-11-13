from django.contrib import admin, messages

from .checkout import cancel_order
from .models import Order, OrderItem, Payment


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


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["number", "status", "first_name", "last_name", "phone", "total", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["number", "phone", "last_name", "payment_reference"]
    date_hierarchy = "created_at"
    inlines = [OrderItemInline, PaymentInline]
    # Money and identity are history: staff change the status and the shipping details, nothing else.
    readonly_fields = [
        "number", "user", "subtotal", "shipping_cost", "total", "payment_gateway",
        "payment_reference", "paid_at", "created_at", "updated_at",
    ]
    actions = ["cancel_unpaid"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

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
