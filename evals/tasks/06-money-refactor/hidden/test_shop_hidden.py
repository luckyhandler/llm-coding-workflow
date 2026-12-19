import ast
import pathlib
import unittest

from shop.cart import Cart
from shop.catalog import CATALOG
from shop.discounts import parse_coupon
from shop.invoice import build_invoice, render_invoice
from shop.money import parse_amount, round_half_up

PACKAGE = pathlib.Path(__file__).with_name("shop")


def cart(*items):
    c = Cart()
    for sku, qty in items:
        c.add(sku, qty)
    return c


def summary(inv):
    return [(l["sku"], l["deal_cents"], l["coupon_cents"], l["net_cents"]) for l in inv["lines"]]


class HiddenShopTest(unittest.TestCase):
    def test_catalog_exact_cents(self):
        self.assertEqual(
            {sku: p.price_cents for sku, p in CATALOG.items()},
            {"COF-1": 1899, "MUG-2": 1250, "BK-3": 2495, "FLT-4": 335,
             "GC-5": 2500, "GRN-6": 6490, "KTL-7": 124999},
        )
        self.assertTrue(all(type(p.price_cents) is int for p in CATALOG.values()))

    def test_no_floats_or_true_division(self):
        for path in sorted(PACKAGE.glob("*.py")):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                with self.subTest(file=path.name, line=getattr(node, "lineno", 0)):
                    self.assertFalse(isinstance(node, ast.Constant) and type(node.value) is float)
                    self.assertFalse(isinstance(node, (ast.Div,)))
                    self.assertFalse(isinstance(node, ast.Name) and node.id == "float")

    def test_parse_amount_edges(self):
        self.assertEqual(parse_amount(" 3.10 "), 310)
        self.assertEqual(parse_amount("0.5"), 50)
        self.assertEqual(parse_amount("007"), 700)
        self.assertEqual(parse_amount("1249.99"), 124999)
        for bad in ("", ".5", "5.", "1e3", "1,000", "+1", "12.3.4", "abc", "١٢"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_amount(bad)

    def test_parse_coupon_edges(self):
        self.assertEqual(parse_coupon("100%"), parse_coupon("100.00%"))
        for bad in ("0%", "100.01%", "0", "0.00", "-5", "5.555", "%", "ten"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build_invoice(cart(("MUG-2", 1)), coupon=bad)

    def test_round_half_up_not_bankers(self):
        self.assertEqual(round_half_up(25, 10), 3)
        self.assertEqual(round_half_up(-25, 10), -3)
        inv = build_invoice(cart(("MUG-2", 1)), coupon="1%")
        self.assertEqual(summary(inv), [("MUG-2", 0, 13, 1237)])
        self.assertEqual(inv["tax_cents"], 235)

    def test_largest_remainder_tie_goes_to_earlier_line(self):
        inv = build_invoice(cart(("MUG-2", 1), ("FLT-4", 1), ("BK-3", 1)), coupon="0.17")
        self.assertEqual(summary(inv), [("MUG-2", 0, 5, 1245), ("FLT-4", 0, 2, 333), ("BK-3", 0, 10, 2485)])
        self.assertEqual(inv["tax_by_category"], {"standard": 300, "reduced": 174})
        self.assertEqual(inv["total_cents"], 4537)

    def test_tax_is_per_category_not_per_line(self):
        inv = build_invoice(cart(("MUG-2", 1), ("FLT-4", 1)))
        self.assertEqual(inv["tax_by_category"], {"standard": 301})
        self.assertEqual(inv["total_cents"], 1886)

    def test_gift_cards_are_never_discounted(self):
        inv = build_invoice(cart(("GC-5", 2)), coupon="5")
        self.assertEqual(summary(inv), [("GC-5", 0, 0, 5000)])
        self.assertEqual(inv["tax_by_category"], {"exempt": 0})
        self.assertEqual(inv["total_cents"], 5000)

    def test_fixed_coupon_capped_at_base(self):
        inv = build_invoice(cart(("FLT-4", 1), ("GC-5", 1)), coupon="50")
        self.assertEqual(summary(inv), [("FLT-4", 0, 335, 0), ("GC-5", 0, 0, 2500)])
        self.assertEqual(inv["discount_cents"], 335)
        self.assertEqual(inv["total_cents"], 2500)

    def test_full_coupon_after_deal(self):
        inv = build_invoice(cart(("COF-1", 4), ("GRN-6", 1)), coupon="100%", deal_skus=("COF-1",))
        self.assertEqual(summary(inv), [("COF-1", 1899, 5697, 0), ("GRN-6", 0, 6490, 0)])
        self.assertEqual(inv["total_cents"], 0)

    def test_large_invoice(self):
        inv = build_invoice(cart(("KTL-7", 3), ("BK-3", 2), ("MUG-2", 5)), coupon="7.25%", deal_skus=("MUG-2",))
        self.assertEqual(summary(inv), [("KTL-7", 0, 27188, 347809), ("BK-3", 0, 362, 4628), ("MUG-2", 1250, 362, 4638)])
        self.assertEqual(inv["tax_by_category"], {"standard": 66965, "reduced": 324})
        self.assertEqual(inv["total_cents"], 424364)
        self.assertEqual(render_invoice(inv).splitlines()[-1], "Total                                       4,243.64")

    def test_all_amounts_are_ints(self):
        inv = build_invoice(cart(("COF-1", 3), ("FLT-4", 2)), coupon="3.33%", deal_skus=("COF-1",))
        for line in inv["lines"]:
            for key in ("unit_cents", "gross_cents", "deal_cents", "coupon_cents", "net_cents"):
                self.assertIs(type(line[key]), int)
        for key in ("subtotal_cents", "discount_cents", "tax_cents", "total_cents"):
            self.assertIs(type(inv[key]), int)
        self.assertTrue(all(type(v) is int for v in inv["tax_by_category"].values()))

    def test_empty_cart(self):
        inv = build_invoice(Cart(), coupon="10%")
        self.assertEqual(inv["lines"], [])
        self.assertEqual(inv["tax_by_category"], {})
        self.assertEqual(inv["total_cents"], 0)

    def test_cart_behaviour_kept(self):
        c = Cart()
        with self.assertRaises(ValueError):
            c.add("MUG-2", 0)
        with self.assertRaises(KeyError):
            c.add("NOPE-1")
        c.add("FLT-4")
        c.add("MUG-2")
        c.add("FLT-4", 2)
        self.assertEqual([(p.sku, q) for p, q in c.lines()], [("FLT-4", 3), ("MUG-2", 1)])


if __name__ == "__main__":
    unittest.main()
