from pathlib import Path
from urllib.parse import quote

from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.database.schema_sync import ensure_schema
from app.models.addon import Addon
from app.models.branch import Branch
from app.models.car import Car


# Metadata for every vehicle that ships with photos in backend/storage.
# Keys match the folder names under backend/storage exactly.
CAR_METADATA = {
    "BMW 5 Series": ("BMW", "5 Series", "Luxury", "Automatic", 5, 8500, 4.9),
    "BYD Atto 3": ("BYD", "Atto 3", "Electric", "Automatic", 5, 4200, 4.8),
    "Ford Everest": ("Ford", "Everest", "SUV", "Automatic", 7, 4500, 4.7),
    "Ford Mustang": ("Ford", "Mustang", "Sports", "Automatic", 4, 9000, 4.9),
    "Ford Ranger": ("Ford", "Ranger", "Pickup", "Automatic", 5, 3800, 4.6),
    "Honda Accord": ("Honda", "Accord", "Sedan", "Automatic", 5, 3500, 4.8),
    "Honda Civic": ("Honda", "Civic", "Sedan", "Automatic", 5, 2800, 4.7),
    "Jeep Wrangler": ("Jeep", "Wrangler", "SUV", "Automatic", 5, 7500, 4.8),
    "Kia Carnival": ("Kia", "Carnival", "Van", "Automatic", 8, 5500, 4.9),
    "Mazda 6": ("Mazda", "6", "Sedan", "Automatic", 5, 3200, 4.6),
    "Mazda MX-5": ("Mazda", "MX-5", "Convertible", "Manual", 2, 6000, 4.9),
    "Mercedes Benz E-Class": ("Mercedes-Benz", "E-Class", "Luxury", "Automatic", 5, 9500, 5.0),
    "Mitsubishi Mirage": ("Mitsubishi", "Mirage", "Hatchback", "Manual", 5, 1800, 4.5),
    "Mitsubishi Xpander": ("Mitsubishi", "Xpander", "SUV", "Automatic", 7, 3200, 4.8),
    "Porsche 911": ("Porsche", "911", "Sports", "Automatic", 2, 15000, 5.0),
    "Suzuki Every Wagon": ("Suzuki", "Every Wagon", "Van", "Manual", 7, 2200, 4.5),
    "Tesla Model 3": ("Tesla", "Model 3", "Electric", "Automatic", 5, 6500, 4.9),
    "Toyota Camry": ("Toyota", "Camry", "Sedan", "Automatic", 5, 3800, 4.8),
    "Toyota Fortuner": ("Toyota", "Fortuner", "SUV", "Automatic", 7, 4800, 4.9),
    "Toyota HiAce": ("Toyota", "HiAce", "Van", "Manual", 12, 5500, 4.8),
    "Toyota Hilux": ("Toyota", "Hilux", "Pickup", "Manual", 5, 3500, 4.7),
    "Toyota Vios": ("Toyota", "Vios", "Sedan", "Automatic", 5, 2200, 4.9),
    "Toyota Wigo": ("Toyota", "Wigo", "Hatchback", "Manual", 5, 1600, 4.6),
}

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
    storage_dir = Path(__file__).resolve().parents[2] / "storage"
    with SessionLocal() as db:
        for values in SEED_BRANCHES:
            if db.query(Branch).filter(Branch.name == values["name"]).first() is None:
                db.add(Branch(**values))
        for values in SEED_ADDONS:
            if db.query(Addon).filter(Addon.code == values["code"]).first() is None:
                db.add(Addon(**values))
        db.flush()
        branches = db.query(Branch).order_by(Branch.id).all()

        for index, (folder, meta) in enumerate(sorted(CAR_METADATA.items())):
            brand, model, category, transmission, seats, price, rating = meta
            plate = f"STO-{index + 1:04d}"
            if db.query(Car).filter(Car.plate_number == plate).first() is not None:
                continue
            main_image = f"{folder}.jpg"
            image_url = "/storage/" + quote(folder) + "/" + quote(main_image)
            payload = {
                "brand": brand,
                "model": model,
                "year": 2024,
                "plate_number": plate,
                "price_per_day": price,
                "category": category,
                "transmission": transmission,
                "seats": seats,
                "rating": rating,
                "image_url": image_url,
                "is_available": True,
                "status": "available",
            }
            if branches:
                payload["branch_id"] = branches[index % len(branches)].id
            db.add(Car(**payload))
        db.commit()
    print(f"Seeded {len(CAR_METADATA)} storage-backed fleet cars.")


if __name__ == "__main__":
    main()
