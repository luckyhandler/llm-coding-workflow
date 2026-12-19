import unittest

from shop.money import format_cents, parse_amount, round_half_up


class MoneyTest(unittest.TestCase):
    def test_round_half_up(self):
        self.assertEqual(round_half_up(5, 2), 3)
        self.assertEqual(round_half_up(4, 2), 2)
        self.assertEqual(round_half_up(-5, 2), -3)
        self.assertEqual(round_half_up(149, 100), 1)
        self.assertEqual(round_half_up(150, 100), 2)

    def test_format_cents(self):
        self.assertEqual(format_cents(123456), "1,234.56")
        self.assertEqual(format_cents(-5), "-0.05")
        self.assertEqual(format_cents(0), "0.00")

    def test_parse_amount(self):
        self.assertEqual(parse_amount("12"), 1200)
        self.assertEqual(parse_amount("12.5"), 1250)
        self.assertEqual(parse_amount("0.29"), 29)
        with self.assertRaises(ValueError):
            parse_amount("12.345")
        with self.assertRaises(ValueError):
            parse_amount("-1")


if __name__ == "__main__":
    unittest.main()
