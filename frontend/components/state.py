"""Filter, sort, favorite and pagination state for the car browser.

The state works with the dictionaries returned by ``GET /cars``. It keeps all
browse options in one place so the UI widgets stay small and reusable.
"""

from __future__ import annotations

import math
from typing import Any


class Paginator:
    """Small paginator that clamps the current page to the result count."""

    def __init__(self, page_size: int) -> None:
        self.page_size = max(1, page_size)
        self.current = 1

    def total_pages(self, total_items: int) -> int:
        return max(1, math.ceil(total_items / self.page_size))

    def clamp(self, total_items: int) -> None:
        self.current = min(max(1, self.current), self.total_pages(total_items))

    def slice(self, items: list[Any]) -> list[Any]:
        self.clamp(len(items))
        start = (self.current - 1) * self.page_size
        return items[start:start + self.page_size]


class BrowseFilters:
    """Every option the user can change on the browse-cars screen."""

    CATEGORIES = [
        "All", "Sedan", "Hatchback", "SUV", "Van", "Pickup",
        "Luxury", "Economy", "Comfort", "Sports", "Electric", "Convertible",
    ]
    SORT_OPTIONS = [
        "Popular", "Available first", "Price: low to high",
        "Price: high to low", "Top rated",
    ]
    TRANSMISSIONS = ["Any", "Automatic", "Manual"]
    SEATS = {"Any": 0, "2+": 2, "4+": 4, "5+": 5, "7+": 7}
    # (lowest inclusive, highest inclusive); None means no upper limit.
    PRICES: dict[str, tuple[int, int | None] | None] = {
        "Any": None,
        "Under ₱2,500": (0, 2499),
        "₱2,500 - ₱3,500": (2500, 3500),
        "₱3,500 - ₱4,500": (3501, 4500),
        "₱4,500+": (4501, None),
    }

    def __init__(self) -> None:
        self._favorites: set[int] = set()
        self._ratings: dict[int, int] = {}
        self.paginator = Paginator(6)
        self.advanced_open = False
        self.reset()

    # ---------- reset ----------

    def reset(self) -> None:
        """Back to defaults. Saved favorites are kept."""
        self.category = "All"
        self.query = ""
        self.sorts: list[str] = []
        self.favorites_only = False
        self.transmission = "Any"
        self.seats = "Any"
        self.price = "Any"
        self.available_only = False
        self.paginator.current = 1

    # ---------- advanced filters ----------

    def advanced_count(self) -> int:
        return sum([
            self.transmission != "Any",
            self.seats != "Any",
            self.price != "Any",
            self.available_only,
        ])

    def is_default(self) -> bool:
        return (
            self.category == "All"
            and not self.query
            and not self.sorts
            and not self.favorites_only
            and self.advanced_count() == 0
        )

    # ---------- favorites ----------

    @staticmethod
    def car_id(car: dict[str, Any]) -> int:
        try:
            return int(car.get("id", 0))
        except (TypeError, ValueError):
            return 0

    def is_favorite(self, car: dict[str, Any]) -> bool:
        return self.car_id(car) in self._favorites

    def toggle_favorite(self, car: dict[str, Any]) -> None:
        car_id = self.car_id(car)
        if car_id in self._favorites:
            self._favorites.remove(car_id)
        else:
            self._favorites.add(car_id)

    # ---------- ratings (kept for this session) ----------

    def user_rating(self, car: dict[str, Any]) -> int | None:
        return self._ratings.get(self.car_id(car))

    def rate(self, car: dict[str, Any], score: int) -> None:
        self._ratings[self.car_id(car)] = max(1, min(5, int(score)))

    def rating(self, car: dict[str, Any]) -> float:
        """Show the stored rating blended with the user's own score."""
        base = float(car.get("rating") or 0)
        score = self.user_rating(car)
        if score is None:
            return base
        return round((base * 10 + score) / 11, 1)

    # ---------- filtering ----------

    @staticmethod
    def _categories(car: dict[str, Any]) -> list[str]:
        categories = car.get("categories")
        if isinstance(categories, list) and categories:
            return [str(item) for item in categories]
        category = str(car.get("category", "")).strip()
        return [category] if category else []

    def _matches_query(self, car: dict[str, Any]) -> bool:
        if not self.query:
            return True
        haystack = " ".join(
            [
                *(str(car.get(field, "")) for field in ("brand", "model", "transmission")),
                *self._categories(car),
            ]
        ).lower()
        return self.query.lower() in haystack

    def _matches_price(self, car: dict[str, Any]) -> bool:
        price_range = self.PRICES.get(self.price)
        if price_range is None:
            return True
        low, high = price_range
        price = float(car.get("price_per_day") or 0)
        return price >= low and (high is None or price <= high)

    def _keep(self, car: dict[str, Any]) -> bool:
        categories = self._categories(car)
        return all([
            self.category == "All" or self.category in categories,
            not self.favorites_only or self.is_favorite(car),
            self._matches_query(car),
            self.transmission == "Any"
            or str(car.get("transmission", "")) == self.transmission,
            int(car.get("seats") or 0) >= self.SEATS[self.seats],
            self._matches_price(car),
            not self.available_only or bool(car.get("is_available", True)),
        ])

    def toggle_sort(self, option: str) -> None:
        """Keep several sort chips active at the same time."""
        if option in self.sorts:
            self.sorts.remove(option)
        else:
            self.sorts.append(option)

    @staticmethod
    def _sort_key(option: str):
        if option == "Available first":
            return lambda car: not bool(car.get("is_available", True))
        if option == "Price: low to high":
            return lambda car: float(car.get("price_per_day") or 0)
        if option == "Price: high to low":
            return lambda car: -float(car.get("price_per_day") or 0)
        if option == "Top rated":
            return lambda car: -float(car.get("rating") or 0)
        return None

    def apply(self, cars: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Filter and sort the API car records (every active sort is applied)."""
        result = [car for car in cars if self._keep(car)]
        for option in reversed(self.sorts):
            key = self._sort_key(option)
            if key is not None:
                result.sort(key=key)
        return result

    def describe(self, count: int) -> str:
        noun = "car" if count == 1 else "cars"
        where = "" if self.category == "All" else f" in {self.category}"
        return f"Showing {count} {noun}{where}"
