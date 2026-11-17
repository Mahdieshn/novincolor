from django.test import TestCase

from .models import Brand, Category, Product
from .search import normalize, tokenize


def make(name, slug, **kwargs):
    return Product.objects.create(name=name, slug=slug, price=1000, **kwargs)


class NormalizeTests(TestCase):
    def test_unifies_arabic_letters_digits_and_zwnj(self):
        self.assertEqual(normalize("كيف  ۱۲۳ ٤٥"), "کیف 123 45")
        self.assertEqual(normalize("تمیز‌کننده"), "تمیز کننده")
        self.assertEqual(normalize("  NC-1204 "), "nc 1204")

    def test_tokenize_dedupes_and_limits(self):
        self.assertEqual(tokenize("پولیش پولیش بدنه"), ["پولیش", "بدنه"])
        self.assertEqual(tokenize("   "), [])
        self.assertEqual(len(tokenize(" ".join(f"w{i}" for i in range(20)))), 8)


class SearchTests(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name="تیراکس", slug="tirax")
        self.cat = Category.objects.create(name="شوینده", slug="wash")
        self.a = make("مایع تمیز کننده شیشه", "a", sku="NC-1204", brand=self.brand, description="<p>مناسب <b>خودرو</b></p>")
        self.b = make("پولیش بدنه خودرو", "b", sku="NC-12040")
        self.c = make("اسپری مشکی", "c")
        self.a.categories.add(self.cat)

    def slugs(self, **params):
        return [p["slug"] for p in self.client.get("/api/products/", params).json()["results"]]

    def test_every_word_must_match_in_any_order(self):
        self.assertEqual(self.slugs(q="شیشه تمیز"), ["a"])
        self.assertEqual(self.slugs(q="شیشه پولیش"), [])

    def test_spacing_and_zwnj_do_not_matter(self):
        self.assertEqual(self.slugs(q="تمیزکننده"), ["a"])
        self.assertEqual(self.slugs(q="تمیز‌کننده"), ["a"])
        self.assertEqual(self.slugs(q="تمیز کنند"), ["a"])

    def test_arabic_letters_and_digits(self):
        self.assertEqual(self.slugs(q="مشكي"), ["c"])
        self.assertEqual(self.slugs(q="nc-۱۲۰۴"), self.slugs(q="nc-1204"))
        self.assertEqual(self.slugs(q="nc-۱۲۰۴")[0], "a")

    def test_searches_brand_category_description_and_html_is_stripped(self):
        self.assertEqual(self.slugs(q="تیراکس"), ["a"])
        self.assertEqual(self.slugs(q="شوینده"), ["a"])
        self.assertEqual(self.slugs(q="مناسب"), ["a"])
        self.assertEqual(self.slugs(q="<b>"), [])

    def test_exact_sku_ranks_first(self):
        self.assertEqual(self.slugs(q="NC-1204")[0], "a")

    def test_title_match_outranks_description_match(self):
        self.assertEqual(self.slugs(q="خودرو")[0], "b")  # in a's description only

    def test_index_follows_renames_and_category_changes(self):
        self.brand.name = "نوین"
        self.brand.save()
        self.assertEqual(self.slugs(q="نوین"), ["a"])
        self.assertEqual(self.slugs(q="تیراکس"), [])
        self.cat.name = "پاک‌کننده ویژه"
        self.cat.save()
        self.assertEqual(self.slugs(q="ویژه"), ["a"])
        self.a.categories.clear()
        self.assertEqual(self.slugs(q="ویژه"), [])

    def test_inactive_products_stay_out(self):
        self.c.status = 0
        self.c.save()
        self.assertEqual(self.slugs(q="اسپری"), [])

    def test_explicit_ordering_still_wins(self):
        self.b.price = 10
        self.b.save()
        self.assertEqual(self.slugs(q="خودرو", ordering="price")[0], "b")
        self.assertEqual(self.slugs(q="خودرو", ordering="-price")[0], "a")


class SuggestTests(TestCase):
    def test_suggestions(self):
        brand = Brand.objects.create(name="منزرنا", slug="menzerna")
        Category.objects.create(name="پولیش واکس", slug="polish-wax")
        make("پولیش زبر", "p1", brand=brand)
        make("اسپری", "p2")
        data = self.client.get("/api/search/suggest/", {"q": "پولیش"}).json()
        self.assertEqual([p["slug"] for p in data["products"]], ["p1"])
        self.assertEqual([c["slug"] for c in data["categories"]], ["polish-wax"])
        self.assertEqual(self.client.get("/api/search/suggest/", {"q": "منزرنا"}).json()["brands"][0]["slug"], "menzerna")

    def test_empty_query(self):
        self.assertEqual(self.client.get("/api/search/suggest/").json(), {"products": [], "categories": [], "brands": []})
