from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.database.schema_sync import ensure_schema
from app.models.addon import Addon
from app.models.branch import Branch
from app.models.car import Car


SEED_CARS = [
    {"brand": "Toyota", "model": "Vios 1.3 XLE", "year": 2024, "plate_number": "NAA-1024", "price_per_day": 2200, "category": "Sedan", "transmission": "Automatic", "seats": 5, "rating": 4.9},
    {"brand": "Mitsubishi", "model": "Xpander GLS", "year": 2024, "plate_number": "NBB-2048", "price_per_day": 3200, "category": "SUV", "transmission": "Automatic", "seats": 7, "rating": 4.8},
    {"brand": "Toyota", "model": "Innova 2.8 E", "year": 2023, "plate_number": "NCC-3096", "price_per_day": 3800, "category": "Van", "transmission": "Automatic", "seats": 7, "rating": 4.9},
    {"brand": "Honda", "model": "CR-V V Turbo", "year": 2024, "plate_number": "NDD-4112", "price_per_day": 4500, "category": "SUV", "transmission": "Automatic", "seats": 5, "rating": 5.0},
    {"brand": "Toyota", "model": "Hiace Commuter", "year": 2023, "plate_number": "NEE-5120", "price_per_day": 5500, "category": "Van", "transmission": "Manual", "seats": 12, "rating": 4.8},
]


SEED_BRANCHES = [
    {"name": "Makati CBD Branch", "city": "Makati", "address": "Ayala Avenue, Makati City", "phone": "(02) 8555-0199"},
    {"name": "NAIA Terminal 3 (Manila)", "city": "Pasay", "address": "NAIA Terminal 3, Pasay City", "phone": "(02) 8555-0200"},
    {"name": "BGC Taguig Hub", "city": "Taguig", "address": "Bonifacio Global City, Taguig", "phone": "(02) 8555-0201"},
    {"name": "Quezon City North", "city": "Quezon City", "address": "North Avenue, Quezon City", "phone": "(02) 8555-0202"},
    {"name": "Cebu Mactan Airport", "city": "Lapu-Lapu", "address": "Mactan-Cebu International Airport", "phone": "(032) 555-0199"},
]

SEED_ADDONS = [
    {"code": "child_seat", "name": "Child safety seat", "daily_price": 250},
    {"code": "additional_driver", "name": "Additional driver", "daily_price": 350},
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    with SessionLocal() as db:
        for values in SEED_BRANCHES:
            if db.query(Branch).filter(Branch.name == values["name"]).first() is None:
                db.add(Branch(**values))
        for values in SEED_ADDONS:
            if db.query(Addon).filter(Addon.code == values["code"]).first() is None:
                db.add(Addon(**values))
        db.flush()
        branches = db.query(Branch).order_by(Branch.id).all()
        for index, values in enumerate(SEED_CARS):
            if db.query(Car).filter(Car.plate_number == values["plate_number"]).first() is None:
                payload = dict(values)
                if branches:
                    payload["branch_id"] = branches[index % len(branches)].id
                db.add(Car(**payload))
        db.commit()
    print(f"Seeded {len(SEED_CARS)} sample Philippine fleet cars and {len(SEED_BRANCHES)} branches.")


if __name__ == "__main__":
    main()
