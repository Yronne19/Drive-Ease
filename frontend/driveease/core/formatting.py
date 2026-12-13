"""Small text-formatting helpers."""


def fmt_money(amount):
    """Philippine peso: 1500 -> '₱1,500', 193.76 -> '₱193.76'"""
    return f"₱{amount:,.0f}" if float(amount).is_integer() else f"₱{amount:,.2f}"


def fmt_date(d):
    return d.strftime("%b %d, %Y")
