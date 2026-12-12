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

LOCATIONS: tuple[str, ...] = (
    "Makati CBD Branch",
    "NAIA Terminal 3 (Manila)",
    "BGC Taguig Hub",
    "Quezon City North",
    "Cebu Mactan Airport",
)

ADD_ONS: tuple[AddOn, ...] = (
    AddOn("insurance", "Comprehensive insurance", 450),
    AddOn("child_seat", "Child safety seat", 250),
    AddOn("additional_driver", "Additional driver", 350),
    AddOn("rfid_easytrip", "Autosweep / Easytrip RFID", 150),
)

PAYMENT_METHODS: tuple[tuple[str, str], ...] = (
    ("cash", "Cash"),
    ("gcash", "GCash"),
    ("maya", "Maya"),
    ("bank_transfer", "Bank transfer (InstaPay / PESONet)"),
    ("card", "Credit / Debit card"),
)

FUEL_LEVELS: tuple[str, ...] = ("Full", "3/4", "1/2", "1/4", "Empty")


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
    internal_note: str = ""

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
