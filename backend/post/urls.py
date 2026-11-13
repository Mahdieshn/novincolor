from django.urls import path

from . import views

urlpatterns = [
    path("post-categories/", views.PostCategoryListView.as_view()),
    path("post-tags/", views.TagListView.as_view()),
    path("posts/", views.PostListView.as_view()),
    path("posts/<str:slug>/", views.PostDetailView.as_view()),
]
