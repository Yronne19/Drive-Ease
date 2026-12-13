import itertools
from datetime import date, timedelta

from driveease.core.constants import AVAILABLE, RESERVED, RENTED, MAINTENANCE
from driveease.models.booking import Booking
from driveease.models.rental_period import RentalPeriod
from driveease.services.price_calculator import PriceCalculator


class BookingService:
    """Stores bookings and works out each car's availability status."""

    def __init__(self, price_calculator: PriceCalculator):
        self.prices = price_calculator
        self._ids = itertools.count(1001)
        self._bookings = []
        self._seed_sample_bookings()

    def _seed_sample_bookings(self):
        today = date.today()
        d = lambda n: today + timedelta(days=n)
        samples = [
            ("Jeep Wrangler", d(-1), d(2), RENTED),
            ("Kia Carnival", d(-2), d(1), RENTED),
            ("Toyota HiAce", d(0), d(3), RESERVED),
            ("Tesla Model 3", d(3), d(6), RESERVED),
            ("Toyota Camry", d(5), d(8), RESERVED),
        ]
        for name, start, end, status in samples:
            self._bookings.append(Booking(next(self._ids), name, start, end,
                                          status=status, mine=False))

    def status_for(self, car, period: RentalPeriod):
        if car.maintenance:
            return MAINTENANCE
        start, end = period.as_range()
        clashes = [b for b in self._bookings
                   if b.car_name == car.name and b.overlaps(start, end)]
        if not clashes:
            return AVAILABLE
        return RENTED if any(b.status == RENTED for b in clashes) else RESERVED

    def book(self, car, period: RentalPeriod):
        if not period.is_set:
            raise ValueError("Select pickup and return dates first.")
        if self.status_for(car, period) != AVAILABLE:
            raise ValueError(f"{car.name} is not available for those dates.")
        _, total = self.prices.breakdown(car, period.days)
        booking = Booking(next(self._ids), car.name, period.pickup, period.dropoff, total)
        self._bookings.append(booking)
        return booking

    def cancel(self, booking_id):
        self._bookings = [b for b in self._bookings
                          if not (b.id == booking_id and b.mine)]

    def my_bookings(self):
        return sorted((b for b in self._bookings if b.mine), key=lambda b: b.start)
