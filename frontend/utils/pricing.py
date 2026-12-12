"""Price calculation for a reservation."""

from __future__ import annotations

from dataclasses import dataclass

from utils.models import ADD_ONS, Vehicle

TAX_RATE = 0.12


@dataclass(frozen=True)
class PriceBreakdown:
    """The cost lines of one reservation."""

    days: int
    base: int
    addons: int
    taxes: int
    total: int


class PricingCalculator:
    """Works out the price of a vehicle rental."""

    def __init__(self, tax_rate: float = TAX_RATE) -> None:
        self.tax_rate = tax_rate

    def addon_daily_price(self, addon_keys: set[str]) -> int:
        """Sum the daily price of the selected extras."""
        return sum(addon.daily_price for addon in ADD_ONS if addon.key in addon_keys)

    def calculate(self, vehicle: Vehicle, days: int, addon_keys: set[str]) -> PriceBreakdown:
        base = vehicle.price * days
        addons = self.addon_daily_price(addon_keys) * days
        taxes = round((base + addons) * self.tax_rate)
        return PriceBreakdown(
            days=days,
            base=base,
            addons=addons,
            taxes=taxes,
            total=base + addons + taxes,
        )
