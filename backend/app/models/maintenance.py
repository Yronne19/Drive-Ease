"""Vehicle maintenance log model."""

from __future__ import annotations

import datetime
from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.car import Car
from app.utils.money import MoneyType


class MaintenanceRecord(Base):
    """Tracks servicing and repairs for fleet vehicles."""

    __tablename__ = "maintenance_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    car_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cars.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    # How many units of the car model are in service under this record.
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cost: Mapped[int] = mapped_column(MoneyType(12, 2), default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    started_at: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    completed_at: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    car: Mapped[Car] = relationship(lazy="selectin")

    def __repr__(self) -> str:
        return f"<MaintenanceRecord id={self.id} car={self.car_id} status={self.status}>"
