"""Seed default Admin, Staff, and Customer accounts with known passwords."""

from __future__ import annotations

from app.core.security import hash_password
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.database.schema_sync import ensure_schema
from app.models.user import User

SEED_USERS: tuple[dict[str, str], ...] = (
    {
        "full_name": "Marco Reyes",
        "email": "admin@driveease.ph",
        "phone": "09171000001",
        "password": "Admin@DriveEase2026",
        "role": "admin",
    },
    {
        "full_name": "Elena Santos",
        "email": "admin2@driveease.ph",
        "phone": "09171000002",
        "password": "DriveEaseAdmin!2026",
        "role": "admin",
    },
    {
        "full_name": "Carlo Mendoza",
        "email": "staff@driveease.ph",
        "phone": "09172000001",
        "password": "Staff@DriveEase2026",
        "role": "staff",
    },
    {
        "full_name": "Bea Villanueva",
        "email": "staff2@driveease.ph",
        "phone": "09172000002",
        "password": "DriveEaseStaff!2026",
        "role": "staff",
    },
    {
        "full_name": "Juan Dela Cruz",
        "email": "customer@driveease.ph",
        "phone": "09173000001",
        "password": "Customer@2026",
        "role": "customer",
    },
)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    created = 0
    with SessionLocal() as db:
        for entry in SEED_USERS:
            existing = db.query(User).filter(User.email == entry["email"]).first()
            if existing is None:
                db.add(
                    User(
                        full_name=entry["full_name"],
                        email=entry["email"],
                        phone=entry["phone"],
                        password_hash=hash_password(entry["password"]),
                        role=entry["role"],
                        is_active=True,
                    )
                )
                created += 1
        db.commit()
    print(f"Seeded {created} new account(s) (total defined: {len(SEED_USERS)}).")


if __name__ == "__main__":
    main()
