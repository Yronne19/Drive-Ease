"""Transactional vehicle maintenance service."""

from __future__ import annotations

import datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.car import Car
from app.models.maintenance import MaintenanceRecord
from app.models.reservation import Reservation
from app.repositories.maintenance_repositories import MaintenanceRepository
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate

maintenance_repository = MaintenanceRepository()


class MaintenanceService:
    def list_records(
        self, db: Session, skip: int, limit: int, car_id: int | None = None
    ) -> list[MaintenanceRecord]:
        return maintenance_repository.get_all(db, skip, limit, car_id)

    def create_record(self, db: Session, data: MaintenanceCreate) -> MaintenanceRecord:
        try:
            car = db.get(Car, data.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {data.car_id} was not found")

            active_rental = db.scalar(
                select(Reservation.id).where(
                    Reservation.car_id == car.id,
                    Reservation.status == "on_rent",
                ).limit(1)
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
            db.commit()
            db.refresh(record)
            return record
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise

    def update_record(
        self, db: Session, record_id: int, data: MaintenanceUpdate
    ) -> MaintenanceRecord:
        try:
            record = maintenance_repository.get_by_id(db, record_id)
            if record is None:
                raise HTTPException(404, f"Maintenance record {record_id} was not found")

            changes = data.model_dump(exclude_unset=True)
            for field, value in changes.items():
                setattr(record, field, value)

            car = db.get(Car, record.car_id)
            if record.status == "completed":
                if record.completed_at is None:
                    record.completed_at = datetime.date.today()
                if car is not None:
                    on_rent = db.scalar(
                        select(Reservation.id).where(
                            Reservation.car_id == car.id,
                            Reservation.status == "on_rent",
                        ).limit(1)
                    )
                    if (
                        on_rent is None
                        and not maintenance_repository.has_active_for_car(
                            db, car.id, ignore_id=record.id
                        )
                    ):
                        car.is_available = True
                        car.status = "available"
                    elif on_rent is not None:
                        car.status = "rented"
            elif car is not None:
                car.is_available = False
                car.status = "maintenance"

            db.commit()
            db.refresh(record)
            return record
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise


maintenance_service = MaintenanceService()
