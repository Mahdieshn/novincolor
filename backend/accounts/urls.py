from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.csrf),
    path("otp/request/", views.otp_request),
    path("otp/verify/", views.otp_verify),
    path("logout/", views.logout_view),
    path("me/", views.me),
    path("addresses/", views.AddressListView.as_view()),
    path("addresses/<int:pk>/", views.AddressDetailView.as_view()),
]
