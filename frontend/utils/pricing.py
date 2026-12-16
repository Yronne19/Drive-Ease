"""Price calculation for a Philippine car reservation (12% VAT)."""

from __future__ import annotations

from dataclasses import dataclass
from utils.models import ADD_ONS, Vehicle

TAX_NUMERATOR = 112
TAX_DENOMINATOR = 100


@dataclass(frozen=True)
class PriceBreakdown:
    """The cost lines of one reservation."""

    days: int
    base: int
    addons: int
    taxes: int
    total: int


class PricingCalculator:
    """Works out a vehicle rental using integer pesos."""

    def addon_daily_price(self, addon_keys: set[str]) -> int:
        """Sum the daily price of the selected extras."""
        return sum(
            (addon.daily_price for addon in ADD_ONS if addon.key in addon_keys),
            0,
        )

    def calculate(
        self,
        vehicle: Vehicle,
        days: int,
        addon_keys: set[str],
        quantity: int = 1,
    ) -> PriceBreakdown:
        quantity = max(1, int(quantity or 1))
        base = vehicle.price * days * quantity
        addons = self.addon_daily_price(addon_keys) * days
        subtotal = base + addons
        taxes = (subtotal * 12 + 50) // 100
        total = subtotal + taxes
        return PriceBreakdown(
            days=days,
            base=base,
            addons=addons,
            taxes=taxes,
            total=total,
        )
