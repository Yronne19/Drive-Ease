from driveease.core.compat import Icons
from driveease.models.car import Car
from driveease.models.review import Review


class CarRepository:
    """Provides cars and reviews. Replace get_all() with an API call later."""

    POPULAR = "Popular"   # not a real category: shows cars marked popular=True

    CATEGORIES = ["All", POPULAR, "Sedan", "Hatchback", "MPV", "Economy", "Comfort",
                  "SUV", "Luxury", "Sports", "Electric", "Van", "Pickup", "Convertible"]

    CATEGORY_ICONS = {
        "Popular": Icons.LOCAL_FIRE_DEPARTMENT,
        "Sedan": Icons.DIRECTIONS_CAR,
        "Hatchback": Icons.DIRECTIONS_CAR,
        "MPV": Icons.DIRECTIONS_CAR_FILLED,
        "Economy": Icons.DIRECTIONS_CAR,
        "Comfort": Icons.DIRECTIONS_CAR,
        "SUV": Icons.DIRECTIONS_CAR_FILLED,
        "Luxury": Icons.DIRECTIONS_CAR_FILLED,
        "Sports": Icons.SPORTS_SCORE,
        "Electric": Icons.ELECTRIC_CAR,
        "Van": Icons.AIRPORT_SHUTTLE,
        "Pickup": Icons.LOCAL_SHIPPING,
        "Convertible": Icons.WB_SUNNY,
    }

    CATEGORY_FEATURES = {
        "Sedan": ["Air conditioning", "Bluetooth", "Rear camera", "Fuel efficient"],
        "Hatchback": ["Air conditioning", "Bluetooth", "Easy parking", "Fuel efficient"],
        "MPV": ["7 seats", "Rear AC vents", "Large trunk", "Rear camera"],
        "Economy": ["Air conditioning", "Bluetooth", "Fuel efficient"],
        "Comfort": ["Air conditioning", "Cruise control", "Apple CarPlay", "Rear camera"],
        "SUV": ["Large trunk", "Rear camera", "Roof rails", "High ground clearance"],
        "Luxury": ["Leather seats", "Premium audio", "Sunroof", "Driver assist"],
        "Sports": ["Sport mode", "Premium audio", "Launch control"],
        "Electric": ["Fast charging", "Driver assist", "Touchscreen navigation"],
        "Van": ["Sliding doors", "Extra luggage space", "Rear AC vents"],
        "Pickup": ["Cargo bed", "Towing hitch", "4x4"],
        "Convertible": ["Soft top", "Sport mode", "Bluetooth"],
    }

    # brand, model, year, category, transmission, seats, fuel, price (PHP/day), rating,
    # maintenance, popular
    _SAMPLE = [
        # Popular cars (same as the dashboard)
        ("Toyota", "Vios", 2024, "Sedan", "Automatic", 5, "Gasoline", 89, 4.7, False, True),
        ("Mitsubishi", "Mirage G4", 2024, "Sedan", "Automatic", 5, "Gasoline", 69, 4.6, False, True),
        ("Mitsubishi", "Xpander", 2024, "MPV", "Automatic", 7, "Gasoline", 129, 4.8, False, True),
        ("Suzuki", "Every Wagon", 2023, "Van", "Automatic", 4, "Gasoline", 99, 4.5, False, True),
        ("Toyota", "Wigo", 2024, "Hatchback", "Automatic", 5, "Gasoline", 59, 4.6, False, True),
        # Other cars
        ("Honda", "Civic", 2024, "Economy", "Automatic", 5, "Gasoline", 48, 4.8, False),
        ("Toyota", "Camry", 2024, "Comfort", "Automatic", 5, "Hybrid", 65, 4.9, False),
        ("Honda", "Accord", 2023, "Comfort", "Automatic", 5, "Gasoline", 62, 4.7, False),
        ("Mazda", "6", 2022, "Comfort", "Automatic", 5, "Gasoline", 58, 4.6, True),
        ("Jeep", "Wrangler", 2024, "SUV", "Automatic", 5, "Gasoline", 89, 5.0, False),
        ("Toyota", "Fortuner", 2024, "SUV", "Automatic", 7, "Diesel", 79, 4.8, False),
        ("Ford", "Everest", 2023, "SUV", "Automatic", 7, "Diesel", 82, 4.7, False),
        ("Mercedes-Benz", "E-Class", 2024, "Luxury", "Automatic", 5, "Gasoline", 150, 4.9, False),
        ("BMW", "5 Series", 2023, "Luxury", "Automatic", 5, "Gasoline", 145, 4.8, False),
        ("Ford", "Mustang", 2023, "Sports", "Automatic", 4, "Gasoline", 120, 4.8, False),
        ("Porsche", "911", 2024, "Sports", "Automatic", 4, "Gasoline", 220, 4.9, True),
        ("Tesla", "Model 3", 2024, "Electric", "Automatic", 5, "Electric", 95, 4.9, False),
        ("BYD", "Atto 3", 2024, "Electric", "Automatic", 5, "Electric", 70, 4.6, False),
        ("Toyota", "HiAce", 2023, "Van", "Manual", 12, "Diesel", 110, 4.7, False),
        ("Kia", "Carnival", 2024, "Van", "Automatic", 8, "Diesel", 100, 4.8, False),
        ("Toyota", "Hilux", 2023, "Pickup", "Manual", 5, "Diesel", 75, 4.7, False),
        ("Ford", "Ranger", 2024, "Pickup", "Automatic", 5, "Diesel", 78, 4.6, False),
        ("Mazda", "MX-5 Miata", 2023, "Convertible", "Manual", 2, "Gasoline", 105, 4.8, False),
    ]

    # Sample reviews for the demo (replace with real ones from the backend)
    _REVIEWS = [
        Review("Maria S.", 5, "Clean car and the pickup was quick."),
        Review("Paolo R.", 4, "Smooth drive. A bit of traffic noise on the highway."),
        Review("Jessa L.", 5, "Staff were friendly and helpful."),
        Review("Mark D.", 5, "Comfortable for a long trip with family."),
        Review("Anne C.", 4, "Good value for the price."),
        Review("Leo T.", 5, "Would rent again."),
    ]

    def __init__(self):
        self._cars = []
        for b, m, y, cat, tr, seats, fuel, price, rating, maint, *extra in self._SAMPLE:
            self._cars.append(Car(
                b, m, y, cat, tr, seats, fuel, price, rating,
                features=list(self.CATEGORY_FEATURES.get(cat, [])),
                maintenance=maint,
                popular=bool(extra and extra[0]),
            ))

    def get_all(self):
        return list(self._cars)

    def find(self, name):
        return next((c for c in self._cars if c.name == name), None)

    def reviews_for(self, car):
        start = self._cars.index(car) % len(self._REVIEWS)
        return [self._REVIEWS[(start + i) % len(self._REVIEWS)] for i in range(3)]

    @classmethod
    def icon_for(cls, category):
        return cls.CATEGORY_ICONS.get(category, Icons.DIRECTIONS_CAR)
