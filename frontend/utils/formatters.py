"""Small text helpers for the DriveEase Philippines screens."""

from __future__ import annotations

def money_value(amount: object | None) -> int:
    """Normalize an API/UI peso amount to the application's integer unit."""
    if amount is None:
        return 0
    text = str(amount).strip().replace(",", "")
    if not text:
        return 0
    whole, _, fraction = text.partition(".")
    if fraction and any(character != "0" for character in fraction):
        raise ValueError("Money values must be whole pesos")
    return int(whole or 0)


def parse_money_input(value: object | None) -> int | None:
    """Parse a user-entered peso amount without using float arithmetic."""
    try:
        return money_value(value)
    except (TypeError, ValueError):
        return None


def money(amount: int | str | None) -> str:
    """Format an integer peso amount, for example 2200 -> '₱2,200.00'."""
    try:
        value = money_value(amount)
    except (TypeError, ValueError):
        value = 0
    return f"₱{value:,}.00"


def plural_days(days: int) -> str:
    """Return '1 day' or '3 days'."""
    return f"{days} day" if days == 1 else f"{days} days"
