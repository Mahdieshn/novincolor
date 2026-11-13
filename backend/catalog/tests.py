from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Brand, Category, Product


def make_product(**kwargs):
    data = {"name": "پولیش", "slug": "polish", "price": 920000}
    data.update(kwargs)
    return Product.objects.create(**data)


class ProductModelTests(TestCase):
    def test_defaults_and_status_values(self):
        product = make_product()
        self.assertEqual(product.status, 0)
        self.assertTrue(product.is_active)
        self.assertEqual(Product.Status.INACTIVE.value, 1)
        self.assertFalse(product.is_in_stock)
        self.assertEqual(product.attributes, [])

    def test_final_price_uses_sale_price(self):
        self.assertEqual(make_product().final_price, 920000)
        self.assertEqual(make_product(slug="b", sale_price=470000).final_price, 470000)

    def test_slug_unique_and_persian_slug_ok(self):
        make_product(slug="پولیش-زبر")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_product(slug="پولیش-زبر")

    def test_database_rejects_sale_price_not_below_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_product(sale_price=920000)

    def test_clean_rejects_bad_sale_price(self):
        with self.assertRaises(ValidationError):
            Product(name="x", slug="x", price=100, sale_price=100).full_clean()

    def test_clean_accepts_valid_attributes(self):
        product = Product(name="x", slug="x", price=100, attributes=[{"name": "رایحه", "value": "سیب"}])
        product.full_clean()

    def test_clean_rejects_bad_attributes(self):
        for bad in ({"a": 1}, [{"name": "رایحه"}], [{"name": "", "value": "x"}], [{"name": "a", "value": "b", "x": 1}], ["x"]):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                Product(name="x", slug="x", price=100, attributes=bad).full_clean()

    def test_categories_and_brand(self):
        brand = Brand.objects.create(name="منزرنا", slug="menzerna")
        product = make_product(brand=brand, stock=3)
        product.categories.add(
            Category.objects.create(name="پولیش واکس", slug="polish-wax"),
            Category.objects.create(name="اسپری", slug="spray"),
        )
        self.assertEqual(product.categories.count(), 2)
        self.assertTrue(product.is_in_stock)
        brand.delete()
        product.refresh_from_db()
        self.assertIsNone(product.brand)
