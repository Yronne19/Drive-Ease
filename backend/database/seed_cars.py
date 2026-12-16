"""Seed the DriveEase fleet (Tagum City, Davao del Norte) from backend/storage photos."""

from __future__ import annotations

import asyncio
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.models.addon import Addon
from app.models.car import Car
from app.utils.categories import compute_categories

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

# Units in the fleet for each car folder.
CAR_QUANTITIES = {
    "BMW 5 Series": 2,
    "BYD Atto 3": 3,
    "Ford Everest": 4,
    "Ford Mustang": 1,
    "Ford Ranger": 3,
    "Honda Accord": 2,
    "Honda Civic": 3,
    "Jeep Wrangler": 2,
    "Kia Carnival": 2,
    "Mazda 6": 2,
    "Mazda MX-5": 1,
    "Mercedes Benz E-Class": 2,
    "Mitsubishi Mirage": 4,
    "Mitsubishi Xpander": 3,
    "Porsche 911": 1,
    "Suzuki Every Wagon": 3,
    "Tesla Model 3": 2,
    "Toyota Camry": 3,
    "Toyota Fortuner": 3,
    "Toyota HiAce": 2,
    "Toyota Hilux": 3,
    "Toyota Vios": 4,
    "Toyota Wigo": 4,
}

SEED_ADDONS = [
    {"code": "child_seat", "name": "Child safety seat", "daily_price": 250},
    {"code": "additional_driver", "name": "Additional driver", "daily_price": 350},
]


async def seed_cars(db: AsyncSession) -> int:
    """Insert the fleet cars and add-ons that do not exist yet."""
    for values in SEED_ADDONS:
        existing = await db.scalar(select(Addon).where(Addon.code == values["code"]))
        if existing is None:
            db.add(Addon(**values))
    await db.flush()

    created = 0
    for index, (folder, meta) in enumerate(sorted(CAR_METADATA.items())):
        brand, model, category, transmission, seats, price, rating = meta
        plate = f"STO-{index + 1:04d}"
        if await db.scalar(select(Car).where(Car.plate_number == plate)) is not None:
            continue
        main_image = f"{folder}.jpg"
        image_url = "/storage/" + quote(folder) + "/" + quote(main_image)
        db.add(
            Car(
                brand=brand,
                model=model,
                year=2024,
                plate_number=plate,
                price_per_day=price,
                category=category,
                categories=compute_categories(category, price, brand, model),
                quantity=CAR_QUANTITIES.get(folder, 1),
                transmission=transmission,
                seats=seats,
                rating=rating,
                image_url=image_url,
                is_available=True,
                status="available",
            )
        )
        created += 1
    await db.commit()
    return created


async def _main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        created = await seed_cars(db)
    await engine.dispose()
    print(f"Seeded {created} storage-backed fleet cars (total defined: {len(CAR_METADATA)}).")


if __name__ == "__main__":
    asyncio.run(_main())
