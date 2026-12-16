import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reservation import Reservation


class ReservationRepository:
    async def get_all(
        self, db: AsyncSession, skip: int = 0, limit: int = 100, customer_id: int | None = None
    ) -> list[Reservation]:
        # Newest booking first, so a new reservation is always at the top
        # (and is never cut off by the page limit).
        statement = (
            select(Reservation)
            .order_by(Reservation.created_at.desc(), Reservation.id.desc())
            .offset(skip)
            .limit(limit)
        )
        if customer_id is not None:
            statement = statement.where(Reservation.customer_id == customer_id)
        return list((await db.scalars(statement)).all())

    async def get_by_id(self, db: AsyncSession, reservation_id: int) -> Reservation | None:
        return await db.get(Reservation, reservation_id)

    async def get_by_reference(self, db: AsyncSession, reference: str) -> Reservation | None:
        return await db.scalar(
            select(Reservation).where(Reservation.reference == reference)
        )

    async def has_overlap(
        self,
        db: AsyncSession,
        car_id: int,
        start_date: datetime.date,
        end_date: datetime.date,
        ignore_id: int | None = None,
    ) -> bool:
        statement = select(Reservation).where(
            Reservation.car_id == car_id,
            Reservation.status != "cancelled",
            Reservation.start_date <= end_date,
            Reservation.end_date >= start_date,
        )
        if ignore_id is not None:
            statement = statement.where(Reservation.id != ignore_id)
        return await db.scalar(statement) is not None

    async def create(self, db: AsyncSession, values: dict) -> Reservation:
        reservation = Reservation(**values)
        db.add(reservation)
        await db.commit()
        await db.refresh(reservation)
        return reservation

    async def update(self, db: AsyncSession, reservation: Reservation, changes: dict) -> Reservation:
        for field, value in changes.items():
            setattr(reservation, field, value)
        await db.commit()
        await db.refresh(reservation)
        return reservation

    async def delete(self, db: AsyncSession, reservation: Reservation) -> None:
        await db.delete(reservation)
        await db.commit()
