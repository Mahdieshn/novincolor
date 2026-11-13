"""Cart validation: the one place that decides what a shopper can really buy.

The cart itself lives in the browser. The server never trusts a price or a
quantity from it; it looks every product up again. Checkout reuses `check_cart`
so the cart screen and the order can never disagree.
"""

from dataclasses import dataclass, field

from catalog.models import Product

MAX_QUANTITY = 99
MAX_LINES = 50

UNAVAILABLE = "unavailable"
OUT_OF_STOCK = "out_of_stock"
INSUFFICIENT_STOCK = "insufficient_stock"
PRICE_CHANGED = "price_changed"

_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _fa(number):
    return str(number).translate(_PERSIAN_DIGITS)


@dataclass
class CartLine:
    """One validated cart line. `product` is None when it can't be bought at all."""

    product_id: int
    quantity: int
    product: Product | None = None
    problems: list = field(default_factory=list)

    @property
    def unit_price(self):
        return self.product.final_price if self.product else None

    @property
    def line_total(self):
        return self.unit_price * self.quantity if self.product else None

    @property
    def max_quantity(self):
        return min(self.product.stock, MAX_QUANTITY) if self.product else 0

    @property
    def orderable(self):
        """True if this line could go into an order as it stands."""
        return not any(p["code"] in (UNAVAILABLE, OUT_OF_STOCK, INSUFFICIENT_STOCK) for p in self.problems)


@dataclass
class CartResult:
    lines: list

    @property
    def has_problems(self):
        return any(line.problems for line in self.lines)

    @property
    def subtotal(self):
        """Sum of lines that exist and are in stock (an over-large quantity still counts as asked)."""
        return sum(
            line.line_total
            for line in self.lines
            if line.product and not any(p["code"] in (UNAVAILABLE, OUT_OF_STOCK) for p in line.problems)
        )


def check_cart(items):
    """`items`: list of dicts with `product` (id), `quantity` and optional `price` (what the shopper saw)."""
    ids = [item["product"] for item in items]
    products = {
        p.id: p
        for p in Product.objects.filter(id__in=ids, status=Product.Status.ACTIVE).prefetch_related("images")
    }

    lines = []
    for item in items:
        product = products.get(item["product"])
        line = CartLine(product_id=item["product"], quantity=item["quantity"], product=product)
        if product is None:
            line.problems.append({"code": UNAVAILABLE, "message": "این محصول دیگر در دسترس نیست."})
        elif product.stock == 0:
            line.problems.append({"code": OUT_OF_STOCK, "message": "این محصول ناموجود است."})
        elif item["quantity"] > line.max_quantity:
            line.problems.append(
                {"code": INSUFFICIENT_STOCK, "message": f"فقط {_fa(line.max_quantity)} عدد موجود است."}
            )
        shown_price = item.get("price")
        if product is not None and shown_price is not None and shown_price != product.final_price:
            line.problems.append({"code": PRICE_CHANGED, "message": "قیمت این محصول تغییر کرده است."})
        lines.append(line)
    return CartResult(lines)
