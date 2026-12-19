import unittest

from shop.cart import Cart
from shop.invoice import build_invoice, render_invoice


def _cart():
    cart = Cart()
    cart.add("COF-1", 3)
    cart.add("MUG-2")
    cart.add("GC-5")
    cart.add("FLT-4", 2)
    return cart


class InvoiceTest(unittest.TestCase):
    def test_subtotal_is_int_cents(self):
        subtotal = _cart().subtotal()
        self.assertIsInstance(subtotal, int)
        self.assertEqual(subtotal, 10117)

    def test_percent_coupon_with_deal(self):
        inv = build_invoice(_cart(), coupon="12.5%", deal_skus=("COF-1",))
        self.assertEqual(
            [(l["sku"], l["deal_cents"], l["coupon_cents"], l["net_cents"]) for l in inv["lines"]],
            [("COF-1", 1899, 475, 3323), ("MUG-2", 0, 156, 1094), ("GC-5", 0, 0, 2500), ("FLT-4", 0, 84, 586)],
        )
        self.assertEqual(inv["tax_by_category"], {"standard": 319, "reduced": 233, "exempt": 0})
        self.assertEqual(inv["discount_cents"], 2614)
        self.assertEqual(inv["total_cents"], 8055)

    def test_fixed_coupon(self):
        inv = build_invoice(_cart(), coupon="10")
        self.assertEqual([l["coupon_cents"] for l in inv["lines"]], [748, 164, 0, 88])
        self.assertEqual(inv["tax_cents"], 663)
        self.assertEqual(inv["total_cents"], 9780)

    def test_render(self):
        inv = build_invoice(_cart(), coupon="12.5%", deal_skus=("COF-1",))
        expected = "\n".join([
            "COF-1  Coffee beans 1kg     3 x     18.99       56.97",
            "MUG-2  Enamel mug           1 x     12.50       12.50",
            "GC-5   Gift card            1 x     25.00       25.00",
            "FLT-4  Paper filters        2 x      3.35        6.70",
            "----------------------------------------------------",
            "Subtotal                                      101.17",
            "Discount                                      -26.14",
            "Tax 19%                                         3.19",
            "Tax 7%                                          2.33",
            "Tax 0%                                          0.00",
            "Total                                          80.55",
        ])
        self.assertEqual(render_invoice(inv), expected)


if __name__ == "__main__":
    unittest.main()
