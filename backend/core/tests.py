from django.test import SimpleTestCase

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
