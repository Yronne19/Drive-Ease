"""Transactional vehicle maintenance service."""

from __future__ import annotations

import datetime

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.car import Car
from app.models.maintenance import MaintenanceRecord
from app.models.reservation import Reservation
from app.repositories.maintenance_repositories import MaintenanceRepository
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate

log = get_logger("maintenance")
maintenance_repository = MaintenanceRepository()


class MaintenanceService:
    async def list_records(
        self, db: AsyncSession, skip: int, limit: int, car_id: int | None = None
    ) -> list[MaintenanceRecord]:
        return await maintenance_repository.get_all(db, skip, limit, car_id)

    @staticmethod
    async def _on_rent_units(db: AsyncSession, car_id: int) -> int:
        """Units of this car that are currently on rent."""
        total = await db.scalar(
            select(func.coalesce(func.sum(Reservation.quantity), 0)).where(
                Reservation.car_id == car_id,
                Reservation.status == "on_rent",
            )
        )
        return int(total or 0)

    async def create_record(self, db: AsyncSession, data: MaintenanceCreate) -> MaintenanceRecord:
        try:
            car = await db.get(Car, data.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {data.car_id} was not found")

            total_units = max(1, int(car.quantity or 1))
            quantity = max(1, int(data.quantity or 1))
            if quantity > total_units:
                raise HTTPException(
                    422,
                    f"This car model has only {total_units} unit(s); "
                    f"cannot service {quantity}.",
                )
            existing_active = await maintenance_repository.active_units_for_car(db, car.id)
            if data.status in {"open", "in_progress"}:
                on_rent = await self._on_rent_units(db, car.id)
                free_units = max(0, total_units - existing_active - on_rent)
                if quantity > free_units:
                    if free_units <= 0:
                        raise HTTPException(
                            409,
                            "All units of this car are on rent or already in service",
                        )
                    raise HTTPException(
                        409,
                        f"Only {free_units} unit(s) of this car can still be serviced "
                        f"({on_rent} on rent, {existing_active} in service)",
                    )

            record = MaintenanceRecord(
                car_id=car.id,
                title=data.title.strip(),
                quantity=quantity,
                description=data.description.strip() if data.description else None,
                cost=data.cost,
                status=data.status,
                started_at=data.started_at or datetime.date.today(),
                completed_at=datetime.date.today() if data.status == "completed" else None,
            )
            db.add(record)
            if data.status in {"open", "in_progress"}:
                active_total = existing_active + quantity
                if active_total >= total_units:
                    car.is_available = False
                    car.status = "maintenance"
                else:
                    car.is_available = True
                    if str(car.status or "").strip().lower() == "maintenance":
                        car.status = "available"
            await db.commit()
            await db.refresh(record)
            log.info("Maintenance opened id=%s car=%s units=%s status=%s", record.id, car.id, quantity, record.status)
            return record
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to create maintenance record for car %s", data.car_id)
            raise

    async def update_record(
        self, db: AsyncSession, record_id: int, data: MaintenanceUpdate
    ) -> MaintenanceRecord:
        try:
            record = await maintenance_repository.get_by_id(db, record_id)
            if record is None:
                raise HTTPException(404, f"Maintenance record {record_id} was not found")

            changes = data.model_dump(exclude_unset=True)
            car = await db.get(Car, record.car_id)
            if car is not None and changes.get("quantity") is not None:
                total_units = max(1, int(car.quantity or 1))
                quantity = max(1, int(changes["quantity"] or 1))
                if quantity > total_units:
                    raise HTTPException(
                        422,
                        f"This car model has only {total_units} unit(s); "
                        f"cannot service {quantity}.",
                    )
                other_active = await maintenance_repository.active_units_for_car(
                    db, car.id, ignore_id=record.id
                )
                if other_active + quantity > total_units:
                    remaining = max(0, total_units - other_active)
                    raise HTTPException(
                        409,
                        f"Only {remaining} unit(s) of this car can still be serviced",
                    )

            for field, value in changes.items():
                setattr(record, field, value)

            if car is not None:
                total_units = max(1, int(car.quantity or 1))
                await db.flush()
                if record.status == "completed":
                    if record.completed_at is None:
                        record.completed_at = datetime.date.today()
                    remaining_active = await maintenance_repository.active_units_for_car(
                        db, car.id, ignore_id=record.id
                    )
                    on_rent = await db.scalar(
                        select(Reservation.id)
                        .where(
                            Reservation.car_id == car.id,
                            Reservation.status == "on_rent",
                        )
                        .limit(1)
                    )
                    if remaining_active >= total_units:
                        car.is_available = False
                        car.status = "maintenance"
                    elif remaining_active > 0 or on_rent is not None:
                        car.is_available = True
                        car.status = "rented" if on_rent is not None else "available"
                    else:
                        car.is_available = True
                        car.status = "available"
                else:
                    other_active = await maintenance_repository.active_units_for_car(
                        db, car.id, ignore_id=record.id
                    )
                    on_rent = await self._on_rent_units(db, car.id)
                    active_total = other_active + max(1, int(record.quantity or 1))
                    if active_total + on_rent > total_units:
                        free_units = max(0, total_units - other_active - on_rent)
                        raise HTTPException(
                            409,
                            f"Only {free_units} unit(s) of this car can be in service "
                            f"({on_rent} on rent)",
                        )
                    if active_total >= total_units:
                        car.is_available = False
                        car.status = "maintenance"
                    else:
                        car.is_available = True
                        if str(car.status or "").strip().lower() == "maintenance":
                            car.status = "available"

            await db.commit()
            await db.refresh(record)
            log.info("Maintenance updated id=%s status=%s units=%s", record.id, record.status, record.quantity)
            return record
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to update maintenance record %s", record_id)
            raise


maintenance_service = MaintenanceService()
