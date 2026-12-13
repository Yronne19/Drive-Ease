from dataclasses import dataclass
from datetime import date, timedelta

from driveease.core.formatting import fmt_date


@dataclass
class RentalPeriod:
    pickup: date = None
    dropoff: date = None

    @property
    def is_set(self):
        return self.pickup is not None and self.dropoff is not None

    @property
    def days(self):
        return (self.dropoff - self.pickup).days if self.is_set else 0

    def as_range(self):
        """Dates used to check availability (today if no dates chosen)."""
        if self.is_set:
            return self.pickup, self.dropoff
        today = date.today()
        return today, today + timedelta(days=1)

    def clear(self):
        self.pickup = self.dropoff = None

    @property
    def label(self):
        if not self.is_set:
            return "No dates selected. Showing availability for today."
        noun = "day" if self.days == 1 else "days"
        return f"{fmt_date(self.pickup)} to {fmt_date(self.dropoff)} · {self.days} {noun}"
