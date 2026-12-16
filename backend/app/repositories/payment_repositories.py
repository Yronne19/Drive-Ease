"""Repository for payment ledger queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.models.reservation import Reservation


class PaymentRepository:
    async def get_all(
        self,
        db: AsyncSession,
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
        return list((await db.scalars(statement)).unique().all())

    async def get_by_id(self, db: AsyncSession, payment_id: int) -> Payment | None:
        return await db.get(Payment, payment_id)

    async def get_by_reference(self, db: AsyncSession, reference: str) -> Payment | None:
        return await db.scalar(
            select(Payment).where(Payment.transaction_reference == reference)
        )

    async def get_for_reservation(
        self, db: AsyncSession, reservation_id: int
    ) -> list[Payment]:
        statement = (
            select(Payment)
            .where(Payment.reservation_id == reservation_id)
            .order_by(Payment.created_at.asc(), Payment.id.asc())
        )
        return list((await db.scalars(statement)).all())
