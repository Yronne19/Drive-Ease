"""Fresh start: drop every table, recreate the schema, and seed base data.

Run from the backend folder:

    ./.venv/Scripts/python.exe database/reset_db.py

After this, the database has only:
  * the default accounts (admin, staff, customer)
  * the 23 storage-backed cars (photos from backend/storage)
  * the two rental add-ons
No reservations, payments, maintenance, or branches.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from database.seed_cars import CAR_METADATA, seed_cars
from database.seed_users import SEED_USERS, seed_users


async def reset() -> None:
    tables = ", ".join(sorted(Base.metadata.tables))
    print(f"Dropping tables: {tables}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        users = await seed_users(db)
        cars = await seed_cars(db)
    await engine.dispose()
    print(f"Fresh database ready: {users} accounts, {cars} cars.")
    print(f"Accounts defined: {len(SEED_USERS)} | Cars defined: {len(CAR_METADATA)}")


if __name__ == "__main__":
    asyncio.run(reset())
