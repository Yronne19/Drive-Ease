"""Data models and Philippine sample data for the reservation screen."""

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
    status: str = "available"
    available_units: int = 1
    quantity: int = 1
    plate_number: str = ""

    @property
    def label(self) -> str:
        return f"{self.name} (₱{self.price:,}.00/day)"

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
    Vehicle("Toyota Vios 1.3 XLE", "Sedan", "Automatic", "5 seats", 2200, "4.9"),
    Vehicle("Mitsubishi Xpander GLS", "SUV", "Automatic", "7 seats", 3200, "4.8"),
    Vehicle("Toyota Innova 2.8 E", "Van", "Automatic", "7 seats", 3800, "4.9"),
)

# DriveEase has one pick-up and return point: Tagum City, Davao del Norte.
PICKUP_CITY = "Tagum City, Davao del Norte"

ADD_ONS: tuple[AddOn, ...] = (
    AddOn("child_seat", "Child safety seat", 250),
    AddOn("additional_driver", "Additional driver", 350),
)

PAYMENT_METHODS: tuple[tuple[str, str], ...] = (
    ("cash", "Cash"),
    ("gcash", "GCash"),
    ("card", "Credit Card"),
)

# Fixed return charges. A full tank costs nothing; each missing sixth is ₱300.
LATE_FEE_PER_HOUR = 500
FUEL_LEVELS: tuple[str, ...] = (
    "Full Tank", "5/6", "4/6", "3/6", "2/6", "1/6", "Empty",
)
FUEL_CHARGES: dict[str, int] = {
    "Full Tank": 0,
    "5/6": 300,
    "4/6": 600,
    "3/6": 900,
    "2/6": 1200,
    "1/6": 1500,
    "Empty": 1800,
}
LEGACY_FUEL_LEVELS: dict[str, str] = {
    "Full": "Full Tank",
    "3/4": "5/6",
    "1/2": "3/6",
    "1/4": "2/6",
    "Empty": "Empty",
}


def normalize_fuel_level(value: str | None) -> str:
    """Return a supported fuel level, mapping old saved levels when needed."""
    text = str(value or "").strip()
    if text in FUEL_CHARGES:
        return text
    if text in LEGACY_FUEL_LEVELS:
        return LEGACY_FUEL_LEVELS[text]
    for level in FUEL_LEVELS:
        if level.lower() == text.lower():
            return level
    return "Full Tank"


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
    quantity: int = 1
    pickup_date: str = field(
        default_factory=lambda: (date.today() + timedelta(days=1)).strftime("%b %d, %Y")
    )
    pickup_time: str = "09:00 AM"
    dropoff_date: str = field(
        default_factory=lambda: (date.today() + timedelta(days=4)).strftime("%b %d, %Y")
    )
    dropoff_time: str = "09:00 AM"
    days: int = 3
    addons: set[str] = field(default_factory=set)
    driver_name: str = ""
    driver_phone: str = ""
    driver_license_no: str = ""
    internal_note: str = ""

    @property
    def vehicle(self) -> Vehicle:
        return self.vehicle_data or find_vehicle(self.vehicle_name)

    @property
    def route(self) -> str:
        return PICKUP_CITY

    @property
    def dates(self) -> str:
        return (
            f"{self.pickup_date} ({self.pickup_time}) – "
            f"{self.dropoff_date} ({self.dropoff_time})"
        )
