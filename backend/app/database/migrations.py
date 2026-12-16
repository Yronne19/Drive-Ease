"""Small, safe schema updates for an existing database.

SQLAlchemy create_all() creates new tables, but it does not add new columns to
an existing table. This module adds the newer car columns when they are missing
and fills the category list for existing cars.
"""

from __future__ import annotations

from sqlalchemy import inspect, select, text

from app.core.logging import get_logger
from app.database.connection import SessionLocal, engine
from app.models.car import Car
from app.utils.categories import compute_categories

log = get_logger("schema")


async def ensure_car_columns() -> None:
    """Add quantity and categories to the cars table if they do not exist."""

    def _add_columns(conn) -> None:
        inspector = inspect(conn)
        tables = inspector.get_table_names()
        if "cars" not in tables:
            return
        columns = {column["name"] for column in inspector.get_columns("cars")}
        if "quantity" not in columns:
            conn.execute(text(
                "ALTER TABLE cars ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
            ))
            log.info("Added cars.quantity column")
        if "categories" not in columns:
            conn.execute(text("ALTER TABLE cars ADD COLUMN categories JSON NULL"))
            log.info("Added cars.categories column")
        if "plate_numbers" not in columns:
            conn.execute(text("ALTER TABLE cars ADD COLUMN plate_numbers JSON NULL"))
            log.info("Added cars.plate_numbers column")
        if "maintenance_records" in tables:
            maint_columns = {
                column["name"] for column in inspector.get_columns("maintenance_records")
            }
            if "quantity" not in maint_columns:
                conn.execute(text(
                    "ALTER TABLE maintenance_records ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
                ))
                log.info("Added maintenance_records.quantity column")
        if "reservations" in tables:
            res_columns = {
                column["name"] for column in inspector.get_columns("reservations")
            }
            if "quantity" not in res_columns:
                conn.execute(text(
                    "ALTER TABLE reservations ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
                ))
                log.info("Added reservations.quantity column")

    async with engine.begin() as conn:
        await conn.run_sync(_add_columns)

    async with SessionLocal() as db:
        cars = (await db.scalars(select(Car))).all()
        changed = False
        for car in cars:
            if not car.categories:
                car.categories = compute_categories(
                    car.category, car.price_per_day, car.brand, car.model
                )
                changed = True
            if not car.plate_numbers and car.plate_number:
                car.plate_numbers = [car.plate_number]
                changed = True
        if changed:
            await db.commit()
