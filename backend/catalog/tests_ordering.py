from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Brand, Category


@override_settings(ADMIN_GATE_ENABLED=False)
class OrderingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.brands = [Brand.objects.create(name=n, slug=n.lower(), sort_order=i) for i, n in enumerate(["C", "A", "B"], 1)]
        cls.cats = [Category.objects.create(name=n, slug=n.lower(), sort_order=i) for i, n in enumerate(["Z", "Y"], 1)]
        cls.admin = get_user_model().objects.create_superuser("09123333333", "test-password")

    def test_api_follows_sort_order(self):
        self.assertEqual([b["name"] for b in self.client.get("/api/brands/").json()], ["C", "A", "B"])
        self.assertEqual([c["name"] for c in self.client.get("/api/categories/").json()], ["Z", "Y"])

    def test_reorder_endpoint(self):
        self.client.force_login(self.admin)
        a, b, c = self.brands[1], self.brands[2], self.brands[0]
        res = self.client.post(reverse("admin:catalog_brand_changelist") + "reorder/", {"ids": [a.pk, b.pk, c.pk]})
        self.assertEqual(res.status_code, 200)
        self.assertEqual([x.name for x in Brand.objects.all()], ["A", "B", "C"])

    def test_reorder_subset_and_bad_ids(self):
        self.client.force_login(self.admin)
        url = reverse("admin:catalog_category_changelist") + "reorder/"
        self.client.post(url, {"ids": [self.cats[1].pk, self.cats[0].pk]})
        self.assertEqual([x.name for x in Category.objects.all()], ["Y", "Z"])
        self.assertEqual(self.client.post(url, {"ids": [9999]}).status_code, 400)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_changelists_render(self):
        self.client.force_login(self.admin)
        for name in ("brand", "category"):
            res = self.client.get(reverse(f"admin:catalog_{name}_changelist"))
            self.assertContains(res, "sort-handle")
