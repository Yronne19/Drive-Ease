from datetime import date


class BookingFilter:
    """Which tab and search text the My bookings page is showing."""

    TABS = ["All", "Upcoming", "Ongoing", "Completed"]

    def __init__(self):
        self.tab = "All"
        self.query = ""

    @staticmethod
    def phase_of(booking):
        today = date.today()
        if booking.start > today:
            return "Upcoming"
        return "Ongoing" if booking.end >= today else "Completed"

    def apply(self, bookings):
        q = self.query.lower()
        return [b for b in bookings
                if self.tab in ("All", self.phase_of(b)) and q in b.car_name.lower()]