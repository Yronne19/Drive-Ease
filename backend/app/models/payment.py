"""Payment ledger model for transactional rental billing."""

from __future__ import annotations

import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.reservation import Reservation
from app.models.user import User
from app.utils.money import MoneyType


class Payment(Base):
    """Represents a payment, deposit, extra charge, or refund on a reservation."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reservation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("reservations.id"), nullable=False, index=True
    )
    amount: Mapped[int] = mapped_column(MoneyType(12, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(30), default="cash", nullable=False)
    payment_type: Mapped[str] = mapped_column(String(20), default="rental", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="paid", nullable=False)
    transaction_reference: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True
    )
    notes: Mapped[str | None] = mapped_column(String(300), nullable=True)
    recorded_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    paid_at: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    reservation: Mapped[Reservation] = relationship(lazy="selectin")
    recorded_by: Mapped[User | None] = relationship(lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<Payment id={self.id} reservation={self.reservation_id} "
            f"type={self.payment_type} amount={self.amount} status={self.status}>"
        )
