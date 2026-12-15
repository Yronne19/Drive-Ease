from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.database.schema_sync import ensure_schema
from app.models.car import Car


SEED_CARS = [
    {"brand": "Toyota", "model": "Vios 1.3 XLE", "year": 2024, "plate_number": "NAA-1024", "price_per_day": 2200, "category": "Sedan", "transmission": "Automatic", "seats": 5, "rating": 4.9},
    {"brand": "Mitsubishi", "model": "Xpander GLS", "year": 2024, "plate_number": "NBB-2048", "price_per_day": 3200, "category": "SUV", "transmission": "Automatic", "seats": 7, "rating": 4.8},
    {"brand": "Toyota", "model": "Innova 2.8 E", "year": 2023, "plate_number": "NCC-3096", "price_per_day": 3800, "category": "Van", "transmission": "Automatic", "seats": 7, "rating": 4.9},
    {"brand": "Honda", "model": "CR-V V Turbo", "year": 2024, "plate_number": "NDD-4112", "price_per_day": 4500, "category": "SUV", "transmission": "Automatic", "seats": 5, "rating": 5.0},
    {"brand": "Toyota", "model": "Hiace Commuter", "year": 2023, "plate_number": "NEE-5120", "price_per_day": 5500, "category": "Van", "transmission": "Manual", "seats": 12, "rating": 4.8},
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    with SessionLocal() as db:
        for values in SEED_CARS:
            if db.query(Car).filter(Car.plate_number == values["plate_number"]).first() is None:
                db.add(Car(**values))
        db.commit()
    print(f"Seeded {len(SEED_CARS)} sample Philippine fleet cars.")


if __name__ == "__main__":
    main()
