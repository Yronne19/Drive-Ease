"""Data models and sample data for the reservation screen."""

from __future__ import annotations

from datetime import date, timedelta
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Vehicle:
    """A car that a customer can rent."""

    name: str
    category: str
    transmission: str
    seats: str
    price: int
    rating: str
    vehicle_id: int | None = None

    @property
    def label(self) -> str:
        return f"{self.name} ({self.category} - ${self.price}/day)"

    @property
    def meta(self) -> str:
        return f"{self.category} · {self.transmission} · {self.seats}"


@dataclass(frozen=True)
class AddOn:
    """An optional extra that costs money per day."""

    key: str
    label: str
    daily_price: int


VEHICLES: tuple[Vehicle, ...] = (
    Vehicle("Toyota Corolla", "Sedan", "Automatic", "5 seats", 65, "4.9"),
    Vehicle("Honda CR-V", "SUV", "Automatic", "5 seats", 78, "4.8"),
    Vehicle("Hyundai Tucson", "SUV", "Automatic", "5 seats", 82, "5.0"),
)

LOCATIONS: tuple[str, ...] = (
    "Downtown branch",
    "Airport terminal 1",
    "Central train station",
    "Northside plaza",
)

ADD_ONS: tuple[AddOn, ...] = (
    AddOn("insurance", "Full protection", 15),
    AddOn("child_seat", "Child seat", 8),
    AddOn("additional_driver", "Additional driver", 10),
)

CUSTOMERS: tuple[tuple[str, str], ...] = (
    ("Olivia Bennett", "olivia.b@email.com"),
    ("James Wilson", "james.w@email.com"),
    ("Sophie Chen", "sophie.c@email.com"),
    ("Daniel Kim", "daniel.k@email.com"),
)


def find_vehicle(name: str | None) -> Vehicle:
    """Return the vehicle with this name, or the first vehicle."""
    for vehicle in VEHICLES:
        if vehicle.name == name:
            return vehicle
    return VEHICLES[0]


@dataclass
class ReservationDraft:
    """The values that the customer entered in the form."""

    vehicle_name: str = VEHICLES[0].name
    vehicle_id: int | None = None
    vehicle_data: Vehicle | None = field(default=None, repr=False)
    pickup_location: str = LOCATIONS[0]
    dropoff_location: str = LOCATIONS[1]
    pickup_date: str = field(
        default_factory=lambda: (date.today() + timedelta(days=1)).strftime("%b %d, %Y")
    )
    pickup_time: str = "09:00 AM"
    dropoff_date: str = field(
        default_factory=lambda: (date.today() + timedelta(days=4)).strftime("%b %d, %Y")
    )
    dropoff_time: str = "09:00 AM"
    days: int = 3
    addons: set[str] = field(default_factory=lambda: {"insurance"})
    driver_name: str = ""
    driver_phone: str = ""
    internal_note: str = "Customer requested a contactless pickup."

    @property
    def vehicle(self) -> Vehicle:
        return self.vehicle_data or find_vehicle(self.vehicle_name)

    @property
    def route(self) -> str:
        return f"{self.pickup_location} → {self.dropoff_location}"

    @property
    def dates(self) -> str:
        return (
            f"{self.pickup_date} ({self.pickup_time}) – "
            f"{self.dropoff_date} ({self.dropoff_time})"
        )
