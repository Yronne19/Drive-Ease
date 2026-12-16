"""Repository for vehicle maintenance records."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.maintenance import MaintenanceRecord


class MaintenanceRepository:
    async def get_all(
        self,
        db: AsyncSession,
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
        return list((await db.scalars(statement)).all())

    async def get_by_id(self, db: AsyncSession, record_id: int) -> MaintenanceRecord | None:
        return await db.get(MaintenanceRecord, record_id)

    async def has_active_for_car(
        self, db: AsyncSession, car_id: int, ignore_id: int | None = None
    ) -> bool:
        statement = select(MaintenanceRecord.id).where(
            MaintenanceRecord.car_id == car_id,
            MaintenanceRecord.status.in_(["open", "in_progress"]),
        )
        if ignore_id is not None:
            statement = statement.where(MaintenanceRecord.id != ignore_id)
        return await db.scalar(statement.limit(1)) is not None

    async def active_units_for_car(
        self, db: AsyncSession, car_id: int, ignore_id: int | None = None
    ) -> int:
        """How many units of this car are in service under active records."""
        statement = select(func.coalesce(func.sum(MaintenanceRecord.quantity), 0)).where(
            MaintenanceRecord.car_id == car_id,
            MaintenanceRecord.status.in_(["open", "in_progress"]),
        )
        if ignore_id is not None:
            statement = statement.where(MaintenanceRecord.id != ignore_id)
        return int(await db.scalar(statement) or 0)
