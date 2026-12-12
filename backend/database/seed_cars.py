from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.models.car import Car


SEED_CARS = [
    {"brand": "Toyota", "model": "Corolla", "year": 2024, "plate_number": "DRV-001", "price_per_day": 65, "category": "Sedan", "transmission": "Automatic", "seats": 5, "rating": 4.9},
    {"brand": "Honda", "model": "CR-V", "year": 2023, "plate_number": "DRV-002", "price_per_day": 78, "category": "SUV", "transmission": "Automatic", "seats": 5, "rating": 4.8},
    {"brand": "Hyundai", "model": "Tucson", "year": 2024, "plate_number": "DRV-003", "price_per_day": 82, "category": "SUV", "transmission": "Automatic", "seats": 5, "rating": 5.0},
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for values in SEED_CARS:
            if db.query(Car).filter(Car.plate_number == values["plate_number"]).first() is None:
                db.add(Car(**values))
        db.commit()
    print(f"Seeded {len(SEED_CARS)} sample cars.")


if __name__ == "__main__":
    main()
