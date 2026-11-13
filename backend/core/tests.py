from django.test import SimpleTestCase, TestCase

from core.models import Province
from core.money import rial_to_toman, toman_to_rial


class MoneyTests(SimpleTestCase):
    def test_conversion(self):
        self.assertEqual(toman_to_rial(4990000), 49900000)
        self.assertEqual(rial_to_toman(49900000), 4990000)

    def test_round_trip(self):
        for amount in (0, 1, 25000, 920000):
            self.assertEqual(rial_to_toman(toman_to_rial(amount)), amount)

    def test_rejects_non_integers_and_fractions(self):
        for bad in (1.5, "100", None, True):
            with self.assertRaises(TypeError):
                toman_to_rial(bad)
        with self.assertRaises(ValueError):
            rial_to_toman(15)


class LocationTests(TestCase):
    def test_provinces_endpoint_lists_cities(self):
        body = self.client.get("/api/provinces/").json()
        self.assertEqual(len(body), 31)
        tehran = next(p for p in body if p["name"] == "تهران")
        self.assertIn("تهران", [c["name"] for c in tehran["cities"]])
        self.assertEqual(set(tehran["cities"][0]), {"id", "name"})

    def test_seed_has_no_empty_province(self):
        self.assertFalse(Province.objects.filter(cities__isnull=True).exists())
