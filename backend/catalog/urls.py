from django.urls import path

from . import views

urlpatterns = [
    path("categories/", views.CategoryListView.as_view()),
    path("brands/", views.BrandListView.as_view()),
    path("search/suggest/", views.SearchSuggestView.as_view()),
    path("products/", views.ProductListView.as_view()),
    path("products/<str:slug>/", views.ProductDetailView.as_view()),
]
