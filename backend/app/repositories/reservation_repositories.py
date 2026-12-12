import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reservation import Reservation


class ReservationRepository:
    def get_all(self, db: Session, skip: int = 0, limit: int = 100, customer_id: int | None = None) -> list[Reservation]:
        statement = select(Reservation).order_by(Reservation.start_date).offset(skip).limit(limit)
        if customer_id is not None:
            statement = statement.where(Reservation.customer_id == customer_id)
        return list(db.scalars(statement).all())

    def get_by_id(self, db: Session, reservation_id: int) -> Reservation | None:
        return db.get(Reservation, reservation_id)

    def has_overlap(self, db: Session, car_id: int, start_date: datetime.date, end_date: datetime.date, ignore_id: int | None = None) -> bool:
        statement = select(Reservation).where(
            Reservation.car_id == car_id,
            Reservation.status != "cancelled",
            Reservation.start_date <= end_date,
            Reservation.end_date >= start_date,
        )
        if ignore_id is not None:
            statement = statement.where(Reservation.id != ignore_id)
        return db.scalar(statement) is not None

    def create(self, db: Session, values: dict) -> Reservation:
        reservation = Reservation(**values)
        db.add(reservation)
        db.commit()
        db.refresh(reservation)
        return reservation

    def update(self, db: Session, reservation: Reservation, changes: dict) -> Reservation:
        for field, value in changes.items():
            setattr(reservation, field, value)
        db.commit()
        db.refresh(reservation)
        return reservation

    def delete(self, db: Session, reservation: Reservation) -> None:
        db.delete(reservation)
        db.commit()
