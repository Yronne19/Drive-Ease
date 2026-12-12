"""Sample records used by the client dashboard UI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReservationRecord:
    reference: str
    customer: str
    vehicle: str
    period: str
    pickup: str
    total: str
    status: str


TODAY_RESERVATIONS: tuple[ReservationRecord, ...] = (
    ReservationRecord("#RE-2048", "Olivia Bennett", "Toyota Corolla", "Jun 18 – Jun 19", "Today, 09:00 AM", "$195.00", "Confirmed"),
    ReservationRecord("#RE-2047", "James Wilson", "Honda CR-V", "Jun 18 – Jun 20", "Today, 10:30 AM", "$340.00", "On rent"),
    ReservationRecord("#RE-2046", "Sophie Chen", "Hyundai Tucson", "Jun 18 – Jun 21", "Today, 11:00 AM", "$275.00", "Confirmed"),
)


ALL_RESERVATIONS: tuple[ReservationRecord, ...] = (
    *TODAY_RESERVATIONS,
    ReservationRecord("#RE-2045", "Daniel Kim", "Kia Sportage", "Jun 17 – Jun 20", "Tomorrow, 09:00 AM", "$240.00", "Pending"),
    ReservationRecord("#RE-2044", "Lucas Martin", "Nissan Almera", "Jun 14 – Jun 16", "Completed", "$165.00", "Completed"),
    ReservationRecord("#RE-2043", "Emma Davis", "Toyota Fortuner", "Jun 17 – Jun 22", "Tomorrow, 10:00 AM", "$525.00", "Confirmed"),
    ReservationRecord("#RE-2042", "Noah Williams", "Suzuki Swift", "Jun 18 – Jun 20", "Today, 01:00 PM", "$110.00", "Pending"),
    ReservationRecord("#RE-2041", "Isabella Moore", "Honda Civic", "Jun 18 – Jun 21", "Today, 02:00 PM", "$210.00", "Cancelled"),
)
