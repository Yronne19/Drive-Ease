"""Helpers that turn a car's total quantity into units that can be booked."""

from __future__ import annotations

import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.maintenance import MaintenanceRecord
from app.models.reservation import Reservation


def car_available_units(car, rented_units: int, maintenance_units: int = 0) -> int:
    """Units a customer can book now (minus rented and in-service units)."""
    status = str(car.status or "").strip().lower()
    quantity = max(1, int(car.quantity or 1))
    service = max(0, int(maintenance_units or 0))
    if status == "unavailable":
        return 0
    if service >= quantity:
        return 0
    if not car.is_available and service <= 0:
        return 0
    return max(0, quantity - max(0, int(rented_units or 0)) - service)


def effective_car_status(car, rented_units: int, maintenance_units: int = 0) -> str:
    """Available, rented, maintenance or unavailable for display."""
    status = str(car.status or "").strip().lower()
    quantity = max(1, int(car.quantity or 1))
    service = max(0, int(maintenance_units or 0))
    if service >= quantity:
        return "maintenance"
    if status == "unavailable" or (not car.is_available and service <= 0):
        return "maintenance" if status == "maintenance" else "unavailable"
    if car_available_units(car, rented_units, service) <= 0:
        return "rented" if int(rented_units or 0) > 0 else "unavailable"
    return "available"


async def active_units_by_car(db: AsyncSession) -> dict[int, int]:
    """Sum of booked units for every car with a current or upcoming booking."""
    today = datetime.date.today()
    rows = await db.execute(
        select(
            Reservation.car_id,
            func.coalesce(func.sum(Reservation.quantity), 0),
        )
        .where(
            Reservation.status.in_(["confirmed", "on_rent"]),
            Reservation.end_date >= today,
        )
        .group_by(Reservation.car_id)
    )
    return {int(car_id): int(units or 0) for car_id, units in rows.all()}


async def maintenance_units_by_car(db: AsyncSession) -> dict[int, int]:
    """Sum of units in service for every car with an open maintenance record."""
    rows = await db.execute(
        select(
            MaintenanceRecord.car_id,
            func.coalesce(func.sum(MaintenanceRecord.quantity), 0),
        )
        .where(MaintenanceRecord.status.in_(["open", "in_progress"]))
        .group_by(MaintenanceRecord.car_id)
    )
    return {int(car_id): int(units or 0) for car_id, units in rows.all()}


async def active_maintenance_units(db: AsyncSession, car_id: int) -> int:
    """Units of one car that are in service right now."""
    total = await db.scalar(
        select(func.coalesce(func.sum(MaintenanceRecord.quantity), 0)).where(
            MaintenanceRecord.car_id == car_id,
            MaintenanceRecord.status.in_(["open", "in_progress"]),
        )
    )
    return int(total or 0)


async def booked_units_for_range(
    db: AsyncSession,
    car_id: int,
    start_date: datetime.date,
    end_date: datetime.date,
    ignore_id: int | None = None,
) -> int:
    """Units already booked for any date in this range."""
    statement = select(
        func.coalesce(func.sum(Reservation.quantity), 0)
    ).where(
        Reservation.car_id == car_id,
        Reservation.status != "cancelled",
        Reservation.start_date <= end_date,
        Reservation.end_date >= start_date,
    )
    if ignore_id is not None:
        statement = statement.where(Reservation.id != ignore_id)
    return int(await db.scalar(statement) or 0)
