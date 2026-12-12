"""Repository for payment ledger queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import Payment
from app.models.reservation import Reservation


class PaymentRepository:
    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        customer_id: int | None = None,
        reservation_id: int | None = None,
    ) -> list[Payment]:
        statement = select(Payment).order_by(Payment.created_at.desc(), Payment.id.desc())
        if customer_id is not None:
            statement = statement.join(Payment.reservation).where(
                Reservation.customer_id == customer_id
            )
        if reservation_id is not None:
            statement = statement.where(Payment.reservation_id == reservation_id)
        statement = statement.offset(skip).limit(limit)
        return list(db.scalars(statement).all())

    def get_by_id(self, db: Session, payment_id: int) -> Payment | None:
        return db.get(Payment, payment_id)

    def get_by_reference(self, db: Session, reference: str) -> Payment | None:
        return db.scalar(select(Payment).where(Payment.transaction_reference == reference))
