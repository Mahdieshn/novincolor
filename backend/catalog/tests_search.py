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
        self.assertEqual(self.client.get("/api/search/suggest/").json(), {"corrected": None, "products": [], "categories": [], "brands": []})


class TypoToleranceTests(TestCase):
    def setUp(self):
        from .search import invalidate_vocabulary

        invalidate_vocabulary()
        make("پولیش بدنه", "a", sku="NC-1")
        make("آبکاری سریع", "b")
        make("اسپری مشکی", "c")

    def get(self, **params):
        return self.client.get("/api/products/", params).json()

    def test_mistyped_word_is_corrected_and_reported(self):
        data = self.get(q="پولیس")
        self.assertEqual([p["slug"] for p in data["results"]], ["a"])
        self.assertEqual(data["search"], {"query": "پولیس", "corrected": "پولیش"})

    def test_swapped_letters(self):
        self.assertEqual(self.get(q="پولشی")["search"]["corrected"], "پولیش")

    def test_exact_flag_searches_the_original(self):
        data = self.get(q="پولیس", exact=1)
        self.assertEqual(data["results"], [])
        self.assertEqual(data["search"]["corrected"], "پولیش")  # offered, but not applied

    def test_known_words_are_never_corrected(self):
        data = self.get(q="پولیش")
        self.assertIsNone(data["search"]["corrected"])
        self.assertNotIn("search", self.get())

    def test_only_the_unknown_word_changes(self):
        data = self.get(q="بدنه پولیس")
        self.assertEqual([p["slug"] for p in data["results"]], ["a"])
        self.assertEqual(data["search"]["corrected"], "بدنه پولیش")

    def test_spelling_variants_match_silently(self):
        data = self.get(q="ابکاری")
        self.assertEqual([p["slug"] for p in data["results"]], ["b"])
        self.assertIsNone(data["search"]["corrected"])

    def test_digits_and_short_or_far_words_are_not_guessed(self):
        self.assertEqual(self.get(q="nc-2")["results"], [])
        self.assertEqual(self.get(q="xyz")["results"], [])
        self.assertEqual(self.get(q="شسیبلاتن")["results"], [])

    def test_suggest_uses_the_correction(self):
        data = self.client.get("/api/search/suggest/", {"q": "پولیس"}).json()
        self.assertEqual([p["slug"] for p in data["products"]], ["a"])
        self.assertEqual(data["corrected"], "پولیش")


class EditDistanceTests(TestCase):
    def test_distances(self):
        from .search import edit_distance

        self.assertEqual(edit_distance("پولیش", "پولیش"), 0)
        self.assertEqual(edit_distance("پولیس", "پولیش"), 0.5)  # sounds alike
        self.assertEqual(edit_distance("پولشی", "پولیش"), 1)  # swapped neighbours
        self.assertEqual(edit_distance("پولی", "پولیش"), 1)  # missing letter
        self.assertGreater(edit_distance("رنگ", "پولیش", 1), 1)


class RelatedWordsTests(TestCase):
    def test_admin_keywords_find_the_product(self):
        p = make("پولیش بدنه", "a", search_keywords="واکس، براق‌کننده\ncompound")
        make("اسپری", "b")
        get = lambda q: [x["slug"] for x in self.client.get("/api/products/", {"q": q}).json()["results"]]  # noqa: E731
        self.assertEqual(get("واکس"), ["a"])
        self.assertEqual(get("براق کننده"), ["a"])
        self.assertEqual(get("COMPOUND"), ["a"])
        p.search_keywords = ""
        p.save()
        self.assertEqual(get("واکس"), [])

    def test_keyword_match_ranks_like_a_title_match(self):
        make("افزودنی", "desc", description="مناسب واکس")
        make("پولیش", "kw", search_keywords="واکس")
        slugs = [x["slug"] for x in self.client.get("/api/products/", {"q": "واکس"}).json()["results"]]
        self.assertEqual(slugs, ["kw", "desc"])
