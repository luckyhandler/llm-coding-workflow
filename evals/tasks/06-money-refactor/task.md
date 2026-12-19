The `shop` package computes invoices with floating-point amounts, which gives
off-by-one-cent totals, and the coupon logic has to grow. Migrate the package
to integer cents and implement the coupon and tax rules below so that all tests
in `test_money.py` and `test_invoice.py` pass.

Money (`shop/money.py`, new):
- `round_half_up(numerator, denominator)`: integer division rounded to the
  nearest int, halves away from zero (`round_half_up(5, 2) == 3`,
  `round_half_up(-5, 2) == -3`).
- `format_cents(cents)`: `123456` -> `"1,234.56"`, `-5` -> `"-0.05"`.
- `parse_amount(text)`: a decimal string with no sign and at most two decimals
  (`"12"`, `"12.5"`, `"12.50"`, surrounding whitespace allowed) -> cents.
  Anything else raises `ValueError`.

Catalog and cart:
- `Product.price` becomes `Product.price_cents` (`int`); convert every price
  exactly. `Cart.subtotal()` returns `int` cents. Keep the cart's validation and
  ordering behaviour.

Invoice: `build_invoice(cart, coupon=None, deal_skus=())`
- `coupon` is `None`, a percentage string such as `"10%"` or `"12.5%"`
  (more than 0, at most 100, up to two decimals), or a fixed amount such as
  `"5"` or `"7.50"` (more than 0, `parse_amount` syntax). Any other value
  raises `ValueError`.
- Deals first: for SKUs in `deal_skus`, every third unit of a line is free.
- The coupon applies to the whole invoice. Gift cards (category `"exempt"`)
  cannot be discounted. The coupon base is the sum of `gross - deal` over all
  other lines. A percentage coupon is worth that percentage of the base, rounded
  half up to whole cents; a fixed coupon is worth its amount, but never more than
  the base.
- The coupon amount is split across the discountable lines in proportion to
  their `gross - deal`, by the largest-remainder method: each line first gets
  the rounded-down share, then the leftover cents go one each to the lines with
  the largest remainders, ties to the earlier line in cart order. The line
  amounts always add up to exactly the coupon amount.
- Tax is computed per category, not per line: for each category in the cart,
  round half up (net of all its lines) x rate. Rates stay in `shop/tax.py`.
- Return value, all amounts `int` cents:
  - `lines`, in cart order, each a dict with `sku`, `name`, `qty`, `unit_cents`,
    `gross_cents`, `deal_cents`, `coupon_cents`, `net_cents`
  - `subtotal_cents` (sum of gross), `discount_cents` (deals + coupon),
    `tax_by_category` (dict `{category: cents}` for the categories in the cart,
    in the order of `RATES`), `tax_cents` (its sum), and
    `total_cents = subtotal_cents - discount_cents + tax_cents`.
- `render_invoice` keeps its line layout and prints one `Tax <rate>%` row per
  category instead of a single `Tax` row (see `test_invoice.py`).

Constraints:
- No floats and no true division (`/`) anywhere in the package.
- Keep the module structure (catalog, cart, discounts, tax, invoice) and put each
  rule in the module that owns it.

Do not change the tests.
