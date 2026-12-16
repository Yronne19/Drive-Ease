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
from app.models.user import User
from app.utils.categories import compute_categories

log = get_logger("schema")


async def ensure_user_columns() -> None:
    """Add account management columns and backfill safe defaults."""

    def _update_columns(conn) -> None:
        inspector = inspect(conn)
        if "users" not in inspector.get_table_names():
            return
        columns = {column["name"] for column in inspector.get_columns("users")}
        added_status = False
        if "username" not in columns:
            conn.execute(text(
                "ALTER TABLE users ADD COLUMN username VARCHAR(50) NULL"
            ))
            log.info("Added users.username column")
        if "address" not in columns:
            conn.execute(text(
                "ALTER TABLE users ADD COLUMN address VARCHAR(255) NULL"
            ))
            log.info("Added users.address column")
        if "status" not in columns:
            conn.execute(text(
                "ALTER TABLE users ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active'"
            ))
            added_status = True
            log.info("Added users.status column")
        if added_status:
            conn.execute(text(
                "UPDATE users SET status = CASE WHEN is_active = 1 THEN 'active' ELSE 'inactive' END"
            ))
        index_names = {
            index["name"] for index in inspector.get_indexes("users")
        }
        if "uq_users_username" not in index_names:
            try:
                conn.execute(text(
                    "CREATE UNIQUE INDEX uq_users_username ON users (username)"
                ))
                log.info("Added unique index on users.username")
            except Exception:
                log.warning("Could not add unique index on users.username")

    async with engine.begin() as conn:
        await conn.run_sync(_update_columns)

    async with SessionLocal() as db:
        users = (await db.scalars(select(User).order_by(User.id))).all()
        used = {user.username for user in users if user.username}
        changed = False
        for user in users:
            if not user.username:
                base = "".join(
                    ch for ch in (user.email or "user").split("@", 1)[0].lower()
                    if ch.isalnum() or ch in "._-"
                ).strip("._-") or "user"
                candidate = base[:50]
                suffix = 2
                while candidate in used:
                    text_suffix = str(suffix)
                    candidate = f"{base[: max(1, 50 - len(text_suffix))]}{text_suffix}"
                    suffix += 1
                user.username = candidate
                used.add(candidate)
                changed = True
            expected_active = user.status == "active"
            if bool(user.is_active) != expected_active:
                user.is_active = expected_active
                changed = True
        if changed:
            await db.commit()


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
        if "odometer" in columns:
            conn.execute(text("ALTER TABLE cars DROP COLUMN odometer"))
            log.info("Removed cars.odometer column")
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
            if "fuel_fee" not in res_columns:
                conn.execute(text(
                    "ALTER TABLE reservations ADD COLUMN fuel_fee DECIMAL(12, 2) NOT NULL DEFAULT 0"
                ))
                log.info("Added reservations.fuel_fee column")
            if "late_minutes" not in res_columns:
                conn.execute(text(
                    "ALTER TABLE reservations ADD COLUMN late_minutes INTEGER NOT NULL DEFAULT 0"
                ))
                log.info("Added reservations.late_minutes column")
            for removed_column in ("odometer_out", "odometer_in"):
                if removed_column in res_columns:
                    conn.execute(text(
                        f"ALTER TABLE reservations DROP COLUMN {removed_column}"
                    ))
                    log.info("Removed reservations.%s column", removed_column)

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
