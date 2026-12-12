"""Small text helpers for the DriveEase screens."""

from __future__ import annotations


def money(amount: int) -> str:
    """Format a whole dollar amount, for example 130 -> '$130'."""
    return f"${amount:,.0f}"


def plural_days(days: int) -> str:
    """Return '1 day' or '3 days'."""
    return f"{days} day" if days == 1 else f"{days} days"
