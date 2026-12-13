from dataclasses import dataclass
from datetime import date

from driveease.core.constants import RESERVED


@dataclass
class Booking:
    id: int
    car_name: str
    start: date
    end: date
    total: float = 0
    status: str = RESERVED        # RESERVED or RENTED
    mine: bool = True             # False for sample bookings by other customers

    @property
    def days(self):
        return (self.end - self.start).days

    def overlaps(self, start, end):
        return self.start < end and start < self.end
