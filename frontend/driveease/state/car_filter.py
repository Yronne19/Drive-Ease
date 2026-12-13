import math

from driveease.core.constants import AVAILABLE
from driveease.services.car_repository import CarRepository


class CarFilter:
    """Every option the user can change on the page, and how it filters cars."""

    SORT_OPTIONS = ["Popular", "Available first", "Price: low to high",
                    "Price: high to low", "Top rated"]
    TRANSMISSIONS = ["Any", "Automatic", "Manual"]
    FUELS = ["Any", "Gasoline", "Diesel", "Hybrid", "Electric"]
    SEATS = {"Any": 0, "2+": 2, "4+": 4, "5+": 5, "7+": 7}
    PRICES = {"Any": (0, math.inf), "Under ₱50": (0, 50), "₱50 - ₱100": (50, 100),
              "₱100 - ₱150": (100, 150), "₱150+": (150, math.inf)}

    def __init__(self):
        self._favorites = set()
        self.reset()

    def reset(self):
        """Back to defaults (favorites are kept)."""
        self.category = "All"
        self.query = ""
        self.sort_by = "Popular"
        self.favorites_only = False
        self.transmission = "Any"
        self.fuel = "Any"
        self.seats = "Any"
        self.price = "Any"
        self.available_only = False

    def advanced_count(self):
        """How many 'More filters' options are switched on."""
        return sum([self.transmission != "Any", self.fuel != "Any",
                    self.seats != "Any", self.price != "Any", self.available_only])

    def is_default(self):
        return (self.category == "All" and not self.query and self.sort_by == "Popular"
                and not self.favorites_only and self.advanced_count() == 0)

    # --- favorites ---
    def is_favorite(self, car):
        return car.name in self._favorites

    def toggle_favorite(self, car):
        self._favorites.symmetric_difference_update({car.name})

    # --- filtering ---
    def _in_category(self, car):
        if self.category == "All":
            return True
        if self.category == CarRepository.POPULAR:
            return car.popular
        return car.category == self.category

    def _keep(self, car, status):
        low, high = self.PRICES[self.price]
        checks = [
            self._in_category(car),
            not self.favorites_only or self.is_favorite(car),
            not self.query or car.matches(self.query),
            self.transmission == "Any" or car.transmission == self.transmission,
            self.fuel == "Any" or car.fuel == self.fuel,
            car.seats >= self.SEATS[self.seats],
            low <= car.price < high,
            not self.available_only or status == AVAILABLE,
        ]
        return all(checks)

    def apply(self, cars, status_of):
        """status_of(car) -> status string."""
        result = [car for car in cars if self._keep(car, status_of(car))]
        if self.sort_by == "Available first":
            result.sort(key=lambda c: status_of(c) != AVAILABLE)
        elif self.sort_by == "Price: low to high":
            result.sort(key=lambda c: c.price)
        elif self.sort_by == "Price: high to low":
            result.sort(key=lambda c: c.price, reverse=True)
        elif self.sort_by == "Top rated":
            result.sort(key=lambda c: c.rating, reverse=True)
        return result

    def describe(self, count):
        noun = "car" if count == 1 else "cars"
        where = "" if self.category == "All" else f" in {self.category}"
        return f"Showing {count} {noun}{where}"
