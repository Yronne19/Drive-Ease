"""Transactional vehicle maintenance service."""

from __future__ import annotations

import datetime

from fastapi import HTTPException
from sqlalchemy import select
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

    async def create_record(self, db: AsyncSession, data: MaintenanceCreate) -> MaintenanceRecord:
        try:
            car = await db.get(Car, data.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {data.car_id} was not found")

            active_rental = await db.scalar(
                select(Reservation.id)
                .where(
                    Reservation.car_id == car.id,
                    Reservation.status == "on_rent",
                )
                .limit(1)
            )
            if active_rental is not None and data.status in {"open", "in_progress"}:
                raise HTTPException(
                    409, "Cannot open maintenance while vehicle is currently on rent"
                )

            record = MaintenanceRecord(
                car_id=car.id,
                title=data.title.strip(),
                description=data.description.strip() if data.description else None,
                cost=data.cost,
                status=data.status,
                started_at=data.started_at or datetime.date.today(),
                completed_at=datetime.date.today() if data.status == "completed" else None,
            )
            db.add(record)
            if data.status in {"open", "in_progress"}:
                car.is_available = False
                car.status = "maintenance"
            await db.commit()
            await db.refresh(record)
            log.info("Maintenance opened id=%s car=%s status=%s", record.id, car.id, record.status)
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

            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(record, field, value)

            car = await db.get(Car, record.car_id)
            if record.status == "completed":
                if record.completed_at is None:
                    record.completed_at = datetime.date.today()
                if car is not None:
                    on_rent = await db.scalar(
                        select(Reservation.id)
                        .where(
                            Reservation.car_id == car.id,
                            Reservation.status == "on_rent",
                        )
                        .limit(1)
                    )
                    if on_rent is None and not await maintenance_repository.has_active_for_car(
                        db, car.id, ignore_id=record.id
                    ):
                        car.is_available = True
                        car.status = "available"
                    elif on_rent is not None:
                        car.status = "rented"
            elif car is not None:
                car.is_available = False
                car.status = "maintenance"

            await db.commit()
            await db.refresh(record)
            log.info("Maintenance updated id=%s status=%s", record.id, record.status)
            return record
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to update maintenance record %s", record_id)
            raise


maintenance_service = MaintenanceService()
