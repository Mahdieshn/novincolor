from django.urls import path

from . import views

urlpatterns = [
    path("cart/validate/", views.cart_validate),
    path("checkout/", views.checkout),
    path("orders/", views.OrderListView.as_view()),
    path("orders/<str:number>/", views.order_detail),
]
