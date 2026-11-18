"""Keep Product.search_title / search_text in sync with the related rows they are built from."""

from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver

from .models import Brand, Category, Product
from .search import rebuild_search


@receiver(m2m_changed, sender=Product.categories.through)
def categories_changed(sender, instance, action, reverse, pk_set, **kwargs):
    if action not in ("post_add", "post_remove", "post_clear"):
        return
    if reverse:  # category.products.add(...)
        rebuild_search(Product.objects.filter(pk__in=pk_set or []))
    else:
        rebuild_search([instance])


@receiver(post_save, sender=Brand)
def brand_saved(sender, instance, created, **kwargs):
    if not created:
        rebuild_search(Product.objects.filter(brand=instance))


@receiver(post_save, sender=Category)
def category_saved(sender, instance, created, **kwargs):
    if not created:
        rebuild_search(Product.objects.filter(categories=instance))
