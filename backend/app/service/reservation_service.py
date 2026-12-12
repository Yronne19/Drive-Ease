import datetime
import secrets

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.reservation import Reservation
from app.repositories.car_repositories import CarRepository
from app.repositories.reservation_repositories import ReservationRepository
from app.repositories.user_repositories import UserRepository
from app.schemas.reservation import ReservationCreate, ReservationUpdate

reservation_repository = ReservationRepository()
car_repository = CarRepository()
user_repository = UserRepository()
ADDON_PRICES = {"insurance": 15, "child_seat": 8, "additional_driver": 10}
TAX_RATE = 0.10


class ReservationService:
    def _require_car(self, db: Session, car_id: int):
        car = car_repository.get_by_id(db, car_id)
        if car is None:
            raise HTTPException(404, f"Car with id {car_id} was not found")
        if not car.is_available:
            raise HTTPException(409, "This car is not available for booking")
        return car

    def _require_customer(self, db: Session, customer_id: int):
        customer = user_repository.get_by_id(db, customer_id)
        if customer is None or not customer.is_active:
            raise HTTPException(404, f"Customer with id {customer_id} was not found")
        return customer

    def _validate_dates(self, start_date: datetime.date, end_date: datetime.date) -> int:
        if end_date < start_date:
            raise HTTPException(422, "end_date must be on or after start_date")
        return max(1, (end_date - start_date).days)

    def _calculate_total(self, car, days: int, addons: list[str]) -> float:
        addons = sorted(set(addons))
        unknown = sorted(set(addons) - ADDON_PRICES.keys())
        if unknown:
            raise HTTPException(422, f"Unknown add-on(s): {', '.join(unknown)}")
        subtotal = days * (car.price_per_day + sum(ADDON_PRICES[item] for item in addons))
        return round(subtotal * (1 + TAX_RATE), 2)

    def _check_overlap(
        self, db: Session, car_id: int, start_date: datetime.date,
        end_date: datetime.date, ignore_id: int | None = None,
    ) -> None:
        if reservation_repository.has_overlap(db, car_id, start_date, end_date, ignore_id):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Car {car_id} is already booked between {start_date} and {end_date}",
            )

    def list_reservations(self, db: Session, skip: int, limit: int, customer_id: int | None = None) -> list[Reservation]:
        return reservation_repository.get_all(db, skip, limit, customer_id)

    def get_reservation(self, db: Session, reservation_id: int) -> Reservation:
        reservation = reservation_repository.get_by_id(db, reservation_id)
        if reservation is None:
            raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
        return reservation

    def create_reservation(self, db: Session, data: ReservationCreate, customer_id: int) -> Reservation:
        customer_id = data.customer_id or customer_id
        self._require_customer(db, customer_id)
        car = self._require_car(db, data.car_id)
        if data.start_date < datetime.date.today():
            raise HTTPException(422, "start_date cannot be in the past")
        days = self._validate_dates(data.start_date, data.end_date)
        self._check_overlap(db, data.car_id, data.start_date, data.end_date)
        values = data.model_dump(exclude={"customer_id"})
        values.update(
            customer_id=customer_id,
            total_price=self._calculate_total(car, days, data.addons),
            addons=sorted(set(data.addons)),
            status="confirmed",
            reference=f"DRV-{secrets.token_hex(4).upper()}",
        )
        return reservation_repository.create(db, values)

    def update_reservation(self, db: Session, reservation_id: int, data: ReservationUpdate) -> Reservation:
        reservation = self.get_reservation(db, reservation_id)
        if reservation.status in {"cancelled", "completed"}:
            raise HTTPException(409, "This reservation can no longer be updated")
        changes = data.model_dump(exclude_unset=True)
        car_id = changes.get("car_id", reservation.car_id)
        start_date = changes.get("start_date", reservation.start_date)
        end_date = changes.get("end_date", reservation.end_date)
        if start_date < datetime.date.today():
            raise HTTPException(422, "start_date cannot be in the past")
        self._validate_dates(start_date, end_date)
        car = car_repository.get_by_id(db, car_id)
        if car is None:
            raise HTTPException(404, f"Car with id {car_id} was not found")
        addons = changes.get("addons", reservation.addons or [])
        changes["total_price"] = self._calculate_total(car, max(1, (end_date - start_date).days), addons)
        self._check_overlap(db, car_id, start_date, end_date, reservation.id)
        return reservation_repository.update(db, reservation, changes)

    def cancel_reservation(self, db: Session, reservation_id: int) -> None:
        reservation = self.get_reservation(db, reservation_id)
        if reservation.status == "cancelled":
            return
        if reservation.status in {"on_rent", "completed"}:
            raise HTTPException(409, "This reservation can no longer be cancelled")
        if reservation.start_date <= datetime.date.today():
            raise HTTPException(409, "A reservation that has started can no longer be cancelled")
        reservation.status = "cancelled"
        db.commit()

    def delete_reservation(self, db: Session, reservation_id: int) -> None:
        reservation_repository.delete(db, self.get_reservation(db, reservation_id))


reservation_service = ReservationService()
