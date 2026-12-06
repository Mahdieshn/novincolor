from django.urls import path

from . import payment_views, views

urlpatterns = [
    path("cart/validate/", views.cart_validate),
    path("checkout/", views.checkout),
    path("orders/", views.OrderListView.as_view()),
    path("orders/active/", views.active_order),
    path("orders/track/", views.track_order),
    path("orders/<str:number>/", views.order_detail),
    path("orders/<str:number>/cancel/", views.order_cancel),
    path("orders/<str:number>/pay/", payment_views.pay),
    path("payments/gateways/", payment_views.payment_gateways),
    path("payments/simulation/", payment_views.payment_simulation, name="payment-simulation"),
    path("payments/callback/<str:gateway_code>/", payment_views.payment_callback, name="payment-callback"),
    path("payments/dev-bank/", payment_views.dev_bank),
]
