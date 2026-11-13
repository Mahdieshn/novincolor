from django.urls import path

from . import views

urlpatterns = [
    path("pages/<slug:slug>/", views.StaticPageView.as_view()),
    path("contact/", views.ContactInfoView.as_view()),
]
