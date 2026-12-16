
"""Safe schema updates for an existing DriveEase database.

SQLAlchemy create_all() creates missing tables, but does not automatically
add new columns to existing tables. This module handles those updates.
"""

from __future__ import annotations

from sqlalchemy import inspect, select, text

from app.core.logging import get_logger
from app.database.connection import SessionLocal, engine
from app.models.car import Car
from app.utils.categories import compute_categories

log = get_logger("schema")


async def ensure_car_columns() -> None:
    """Add missing columns and drop retired odometer columns."""

    def _add_columns(conn) -> None:
        inspector = inspect(conn)
        tables = inspector.get_table_names()

        # --------------------------------------------------
        # CARS TABLE
        # --------------------------------------------------
        if "cars" in tables:
            car_columns = {
                column["name"]
                for column in inspector.get_columns("cars")
            }

            car_updates = {
                "quantity": (
                    "ALTER TABLE cars "
                    "ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
                ),
                "categories": (
                    "ALTER TABLE cars "
                    "ADD COLUMN categories JSON NULL"
                ),
                "plate_numbers": (
                    "ALTER TABLE cars "
                    "ADD COLUMN plate_numbers JSON NULL"
                ),
                "transmission": (
                    "ALTER TABLE cars "
                    "ADD COLUMN transmission VARCHAR(30) NOT NULL DEFAULT 'Automatic'"
                ),
                "seats": (
                    "ALTER TABLE cars "
                    "ADD COLUMN seats INTEGER NOT NULL DEFAULT 5"
                ),
                "rating": (
                    "ALTER TABLE cars "
                    "ADD COLUMN rating FLOAT NOT NULL DEFAULT 0"
                ),
                "color": (
                    "ALTER TABLE cars "
                    "ADD COLUMN color VARCHAR(30) NULL"
                ),
                "fuel_type": (
                    "ALTER TABLE cars "
                    "ADD COLUMN fuel_type VARCHAR(20) NOT NULL DEFAULT 'Gasoline'"
                ),
                "is_available": (
                    "ALTER TABLE cars "
                    "ADD COLUMN is_available BOOLEAN NOT NULL DEFAULT TRUE"
                ),
                "status": (
                    "ALTER TABLE cars "
                    "ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'available'"
                ),
            }

            for column_name, sql in car_updates.items():
                if column_name not in car_columns:
                    conn.execute(text(sql))
                    log.info(f"Added cars.{column_name} column")

            # The odometer feature was removed. The column is a plain integer
            # with no foreign key, so it is safe to drop from older databases.
            if "odometer" in car_columns:
                conn.execute(text("ALTER TABLE cars DROP COLUMN odometer"))
                log.info("Dropped retired cars.odometer column")

        # --------------------------------------------------
        # USERS TABLE
        # --------------------------------------------------
        if "users" in tables:
            user_columns = {
                column["name"]
                for column in inspector.get_columns("users")
            }

            if "license_number" not in user_columns:
                conn.execute(text(
                    "ALTER TABLE users "
                    "ADD COLUMN license_number VARCHAR(50) NULL"
                ))
                log.info("Added users.license_number column")

        # --------------------------------------------------
        # MAINTENANCE RECORDS TABLE
        # --------------------------------------------------
        if "maintenance_records" in tables:
            maint_columns = {
                column["name"]
                for column in inspector.get_columns("maintenance_records")
            }

            if "quantity" not in maint_columns:
                conn.execute(text(
                    "ALTER TABLE maintenance_records "
                    "ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
                ))
                log.info("Added maintenance_records.quantity column")

        # --------------------------------------------------
        # RESERVATIONS TABLE
        # --------------------------------------------------
        if "reservations" in tables:
            res_columns = {
                column["name"]
                for column in inspector.get_columns("reservations")
            }

            reservation_updates = {
                "quantity": (
                    "ALTER TABLE reservations "
                    "ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"
                ),
                "fuel_out": (
                    "ALTER TABLE reservations "
                    "ADD COLUMN fuel_out VARCHAR(20) NULL"
                ),
                "fuel_in": (
                    "ALTER TABLE reservations "
                    "ADD COLUMN fuel_in VARCHAR(20) NULL"
                ),
                "checked_out_at": (
                    "ALTER TABLE reservations "
                    "ADD COLUMN checked_out_at DATETIME NULL"
                ),
                "returned_at": (
                    "ALTER TABLE reservations "
                    "ADD COLUMN returned_at DATETIME NULL"
                ),
            }

            for column_name, sql in reservation_updates.items():
                if column_name not in res_columns:
                    conn.execute(text(sql))
                    log.info(f"Added reservations.{column_name} column")

            # Drop the retired odometer columns. They are plain integers with
            # no foreign key dependencies, so existing reservations stay intact.
            for retired_column in ("odometer_out", "odometer_in"):
                if retired_column in res_columns:
                    conn.execute(text(
                        f"ALTER TABLE reservations DROP COLUMN {retired_column}"
                    ))
                    log.info(f"Dropped retired reservations.{retired_column} column")

    # Run schema changes using the synchronous connection provided by run_sync.
    async with engine.begin() as conn:
        await conn.run_sync(_add_columns)

    # --------------------------------------------------
    # UPDATE EXISTING CAR DATA
    # --------------------------------------------------
    async with SessionLocal() as db:
        cars = (await db.scalars(select(Car))).all()

        changed = False

        for car in cars:
            if not car.categories:
                car.categories = compute_categories(
                    car.category,
                    car.price_per_day,
                    car.brand,
                    car.model,
                )
                changed = True

            if not car.plate_numbers and car.plate_number:
                car.plate_numbers = [car.plate_number]
                changed = True

        if changed:
            await db.commit()
            log.info("Updated existing car categories and plate numbers")
