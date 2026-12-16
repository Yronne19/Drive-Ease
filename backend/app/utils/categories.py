"""Category helpers for DriveEase cars.

A car can belong to several categories. The main category is chosen by the
admin. Extra categories are added automatically by simple rules.
"""

from __future__ import annotations

from typing import Iterable

# Most comfortable cars in the fleet.
COMFORT_MODELS: frozenset[str] = frozenset({
    "bmw 5 series",
    "mercedes-benz e-class",
    "toyota camry",
    "honda accord",
    "mazda 6",
    "kia carnival",
})

# Cars under this daily price are also Economy cars.
ECONOMY_PRICE_LIMIT = 2500


def derived_categories(
    category: str | None,
    price_per_day: int | float | None,
    brand: str | None,
    model: str | None,
) -> list[str]:
    """Return the categories that follow from the car's own details."""
    result: list[str] = []
    main = (category or "").strip()
    if main:
        result.append(main)
    price = float(price_per_day or 0)
    if 0 < price < ECONOMY_PRICE_LIMIT:
        result.append("Economy")
    full_name = f"{brand or ''} {model or ''}".strip().casefold()
    if full_name in COMFORT_MODELS:
        result.append("Comfort")
    if main.casefold() == "comfort":
        result.append("Comfort")
    return _unique(result)


def compute_categories(
    category: str | None,
    price_per_day: int | float | None,
    brand: str | None,
    model: str | None,
    extras: Iterable[str] | None = None,
) -> list[str]:
    """Combine the main category, admin-chosen extras and automatic rules."""
    main = (category or "Sedan").strip() or "Sedan"
    result: list[str] = [main]
    if extras:
        result.extend(str(item).strip() for item in extras if str(item).strip())
    result.extend(derived_categories(main, price_per_day, brand, model))
    return _unique(result)


def _unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.casefold()
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result
