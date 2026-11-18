from django.urls import path

from . import views

urlpatterns = [
    path("products/<str:slug>/comments/", views.ProductCommentListCreateView.as_view()),
    path("posts/<str:slug>/comments/", views.PostCommentListCreateView.as_view()),
]
