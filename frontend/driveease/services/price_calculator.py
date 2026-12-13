from driveease.core.formatting import fmt_money


class PriceCalculator:
    INSURANCE_PER_DAY = 8
    SERVICE_FEE = 5
    TAX_RATE = 0.12

    def breakdown(self, car, days):
        """Returns ([(label, amount), ...], total)."""
        rental = car.price * days
        insurance = self.INSURANCE_PER_DAY * days
        subtotal = rental + insurance + self.SERVICE_FEE
        tax = round(subtotal * self.TAX_RATE, 2)
        noun = "day" if days == 1 else "days"
        lines = [
            (f"{car.price_text} x {days} {noun}", rental),
            (f"Insurance ({fmt_money(self.INSURANCE_PER_DAY)}/day)", insurance),
            ("Service fee", self.SERVICE_FEE),
            (f"Tax ({int(self.TAX_RATE * 100)}%)", tax),
        ]
        return lines, round(subtotal + tax, 2)
