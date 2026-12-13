from dataclasses import dataclass, field

from driveease.core.formatting import fmt_money


@dataclass
class Car:
    brand: str
    model: str
    year: int
    category: str
    transmission: str
    seats: int
    fuel: str
    price: float
    rating: float
    features: list = field(default_factory=list)
    maintenance: bool = False
    popular: bool = False
    image_urls: list = field(default_factory=list)   # e.g. ["images/camry_front.png", ...]

    @property
    def name(self):
        return f"{self.brand} {self.model}"

    @property
    def specs(self):
        return f"{self.transmission} · {self.seats} seats · {self.fuel}"

    @property
    def price_text(self):
        return fmt_money(self.price)

    def matches(self, query):
        query = query.lower()
        return any(query in f.lower() for f in (self.name, self.category, self.fuel, self.brand))
