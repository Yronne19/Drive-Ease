"""Repository for vehicle maintenance records."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.maintenance import MaintenanceRecord


class MaintenanceRepository:
    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        car_id: int | None = None,
    ) -> list[MaintenanceRecord]:
        statement = select(MaintenanceRecord).order_by(
            MaintenanceRecord.created_at.desc(), MaintenanceRecord.id.desc()
        )
        if car_id is not None:
            statement = statement.where(MaintenanceRecord.car_id == car_id)
        statement = statement.offset(skip).limit(limit)
        return list(db.scalars(statement).all())

    def get_by_id(self, db: Session, record_id: int) -> MaintenanceRecord | None:
        return db.get(MaintenanceRecord, record_id)

    def has_active_for_car(
        self, db: Session, car_id: int, ignore_id: int | None = None
    ) -> bool:
        statement = select(MaintenanceRecord.id).where(
            MaintenanceRecord.car_id == car_id,
            MaintenanceRecord.status.in_(["open", "in_progress"]),
        )
        if ignore_id is not None:
            statement = statement.where(MaintenanceRecord.id != ignore_id)
        return db.scalar(statement.limit(1)) is not None
