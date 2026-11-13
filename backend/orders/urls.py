from django.urls import path

from . import views

urlpatterns = [
    path("cart/validate/", views.cart_validate),
]
