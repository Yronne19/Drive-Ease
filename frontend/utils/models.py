"""Data models and sample data for the reservation screen."""

from __future__ import annotations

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
    Vehicle("Toyota Camry", "Comfort", "Automatic", "5 seats", 65, "4.9"),
    Vehicle("Honda Civic", "Economy", "Automatic", "5 seats", 48, "4.8"),
    Vehicle("Jeep Wrangler", "SUV", "Automatic", "5 seats", 89, "5.0"),
)

LOCATIONS: tuple[str, ...] = (
    "Downtown Main Branch",
    "International Airport (Terminal 1)",
    "Central Train Station",
    "Northside Plaza",
)

ADD_ONS: tuple[AddOn, ...] = (
    AddOn("insurance", "Full Collision Protection (+$15/day)", 15),
    AddOn("gps", "GPS Navigation System (+$8/day)", 8),
    AddOn("child_seat", "Child Safety Seat (+$10/day)", 10),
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
    pickup_location: str = LOCATIONS[0]
    dropoff_location: str = LOCATIONS[1]
    pickup_date: str = "2026-12-12"
    pickup_time: str = "10:00 AM"
    dropoff_date: str = "2026-12-15"
    dropoff_time: str = "10:00 AM"
    days: int = 3
    addons: set[str] = field(default_factory=set)
    driver_name: str = ""
    driver_phone: str = ""

    @property
    def vehicle(self) -> Vehicle:
        return find_vehicle(self.vehicle_name)

    @property
    def route(self) -> str:
        return f"{self.pickup_location} → {self.dropoff_location}"

    @property
    def dates(self) -> str:
        return (
            f"{self.pickup_date} ({self.pickup_time}) – "
            f"{self.dropoff_date} ({self.dropoff_time})"
        )
