"""Transactional reservation business logic (Philippines rental rules)."""

from __future__ import annotations

import datetime
import secrets

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.car import Car
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.core.security import hash_password
from app.repositories.car_repositories import CarRepository
from app.repositories.maintenance_repositories import MaintenanceRepository
from app.repositories.reservation_repositories import ReservationRepository
from app.repositories.user_repositories import UserRepository
from app.schemas.reservation import (
    ReservationCheckout,
    ReservationCreate,
    ReservationReturn,
    ReservationUpdate,
)
from app.utils.money import to_int_money

reservation_repository = ReservationRepository()
car_repository = CarRepository()
user_repository = UserRepository()
maintenance_repository = MaintenanceRepository()

ADDON_PRICES: dict[str, int] = {
    "child_seat": 250,
    "additional_driver": 350,
}
TAX_NUMERATOR = 112  # 100% + 12% Philippine VAT
TAX_DENOMINATOR = 100


def _utc_now_naive() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _money(value: object | None) -> int:
    return to_int_money(value)


class ReservationService:
    def _supports_row_lock(self, db: Session) -> bool:
        bind = db.get_bind()
        return bind is not None and bind.dialect.name != "sqlite"

    def _lock_car(self, db: Session, car_id: int) -> Car | None:
        stmt = select(Car).where(Car.id == car_id)
        if self._supports_row_lock(db):
            stmt = stmt.with_for_update()
        return db.scalar(stmt)

    def _lock_reservation(self, db: Session, reservation_id: int) -> Reservation | None:
        stmt = select(Reservation).where(Reservation.id == reservation_id)
        if self._supports_row_lock(db):
            stmt = stmt.with_for_update()
        return db.scalar(stmt)

    def _require_car(self, db: Session, car_id: int, lock: bool = False) -> Car:
        car = self._lock_car(db, car_id) if lock else car_repository.get_by_id(db, car_id)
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

    def _walk_in_customer(self, db: Session, data: ReservationCreate) -> User:
        """Create a guest customer record for a walk-in with no account."""
        name = (data.driver_name or "").strip()
        phone = (data.driver_phone or "").strip()
        license_no = (data.driver_license_no or "").strip().upper()
        if len(name) < 2:
            raise HTTPException(422, "Enter the walk-in customer's full name")
        if len(phone) < 7:
            raise HTTPException(422, "Enter the walk-in customer's mobile number")
        if len(license_no) < 4:
            raise HTTPException(422, "Enter the driver's license number (min 4 characters)")
        guest = User(
            full_name=" ".join(name.split()),
            email=f"walkin-{secrets.token_hex(5)}@guest.driveease.ph",
            phone=phone,
            license_number=license_no,
            password_hash=hash_password(secrets.token_hex(16)),
            role="customer",
            is_active=True,
        )
        db.add(guest)
        db.flush()
        return guest

    def _validate_dates(self, start_date: datetime.date, end_date: datetime.date) -> int:
        if end_date < start_date:
            raise HTTPException(422, "end_date must be on or after start_date")
        return max(1, (end_date - start_date).days)

    def _calculate_total(self, car: Car, days: int, addons: list[str]) -> int:
        unique_addons = sorted(set(addons))
        unknown = sorted(set(unique_addons) - ADDON_PRICES.keys())
        if unknown:
            raise HTTPException(422, f"Unknown add-on(s): {', '.join(unknown)}")
        daily_rate = car.price_per_day
        addon_daily = sum(ADDON_PRICES[item] for item in unique_addons)
        subtotal = days * (daily_rate + addon_daily)
        return (subtotal * TAX_NUMERATOR + TAX_DENOMINATOR // 2) // TAX_DENOMINATOR

    def _check_overlap(
        self,
        db: Session,
        car_id: int,
        start_date: datetime.date,
        end_date: datetime.date,
        ignore_id: int | None = None,
    ) -> None:
        if reservation_repository.has_overlap(db, car_id, start_date, end_date, ignore_id):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Car {car_id} is already booked between {start_date} and {end_date}",
            )

    @staticmethod
    def sync_payment_status(reservation: Reservation) -> None:
        if reservation.payment_status == "refunded":
            return
        grand_total = reservation.total_price + reservation.late_fee + reservation.damage_fee
        paid = _money(reservation.amount_paid or 0)
        if paid <= 0:
            reservation.payment_status = "unpaid"
        elif paid < grand_total:
            reservation.payment_status = "partial"
        else:
            reservation.payment_status = "paid"

    def list_reservations(
        self, db: Session, skip: int, limit: int, customer_id: int | None = None
    ) -> list[Reservation]:
        return reservation_repository.get_all(db, skip, limit, customer_id)

    def get_reservation(self, db: Session, reservation_id: int) -> Reservation:
        reservation = reservation_repository.get_by_id(db, reservation_id)
        if reservation is None:
            raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
        return reservation

    def create_reservation(
        self, db: Session, data: ReservationCreate, customer_id: int
    ) -> Reservation:
        if data.walk_in:
            target_customer_id = self._walk_in_customer(db, data).id
        else:
            target_customer_id = data.customer_id or customer_id
            self._require_customer(db, target_customer_id)
        if data.start_date < datetime.date.today():
            raise HTTPException(422, "start_date cannot be in the past")
        days = self._validate_dates(data.start_date, data.end_date)

        try:
            car = self._require_car(db, data.car_id, lock=True)
            self._check_overlap(db, data.car_id, data.start_date, data.end_date)
            values = data.model_dump(exclude={"customer_id", "walk_in"})
            if (values.get("driver_name") or "").strip():
                values["driver_name"] = " ".join(values["driver_name"].split())
            if values.get("driver_license_no"):
                values["driver_license_no"] = values["driver_license_no"].strip().upper() or None
            values.update(
                customer_id=target_customer_id,
                total_price=self._calculate_total(car, days, data.addons),
                payment_status="unpaid",
                amount_paid=0,
                late_fee=0,
                damage_fee=0,
                addons=sorted(set(data.addons)),
                status="confirmed",
                reference=f"DRV-{secrets.token_hex(4).upper()}",
            )
            reservation = Reservation(**values)
            db.add(reservation)
            db.commit()
            db.refresh(reservation)
            return reservation
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise

    def update_reservation(
        self, db: Session, reservation_id: int, data: ReservationUpdate
    ) -> Reservation:
        try:
            reservation = self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status in {"cancelled", "completed"}:
                raise HTTPException(409, "This reservation can no longer be updated")

            changes = data.model_dump(exclude_unset=True)
            car_id = changes.get("car_id", reservation.car_id)
            start_date = changes.get("start_date", reservation.start_date)
            end_date = changes.get("end_date", reservation.end_date)

            if (
                "start_date" in changes or "end_date" in changes
            ) and start_date < datetime.date.today():
                raise HTTPException(422, "start_date cannot be in the past")
            days = self._validate_dates(start_date, end_date)

            car = self._lock_car(db, car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {car_id} was not found")
            if car_id != reservation.car_id and not car.is_available:
                raise HTTPException(409, "The selected replacement vehicle is not available")

            addons = changes.get("addons", reservation.addons or [])
            if any(k in changes for k in ("car_id", "start_date", "end_date", "addons")):
                changes["total_price"] = self._calculate_total(car, days, addons)
            if "addons" in changes and changes["addons"] is not None:
                changes["addons"] = sorted(set(changes["addons"]))

            if changes.get("status") != "cancelled":
                self._check_overlap(db, car_id, start_date, end_date, reservation.id)

            new_status = changes.get("status")
            if new_status == "on_rent":
                if reservation.status != "confirmed":
                    raise HTTPException(409, "Only confirmed reservations can move to on_rent")
                if not car.is_available:
                    raise HTTPException(409, "Vehicle is currently unavailable")
                car.is_available = False
                car.status = "rented"
                if not reservation.checked_out_at:
                    reservation.checked_out_at = _utc_now_naive()
            elif new_status == "completed":
                if reservation.status != "on_rent":
                    raise HTTPException(409, "Only active rentals can be marked completed")
                if not reservation.returned_at:
                    reservation.returned_at = _utc_now_naive()
                if not maintenance_repository.has_active_for_car(db, car.id):
                    car.is_available = True
                    car.status = "available"

            for field, value in changes.items():
                setattr(reservation, field, value)
            self.sync_payment_status(reservation)
            db.commit()
            db.refresh(reservation)
            return reservation
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise

    def checkout_reservation(
        self, db: Session, reservation_id: int, data: ReservationCheckout, staff_id: int
    ) -> Reservation:
        """Atomically hand over a vehicle, lock availability, and record deposit/payment."""
        try:
            reservation = self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status != "confirmed":
                raise HTTPException(409, "Only confirmed reservations can be checked out")

            car = self._lock_car(db, reservation.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {reservation.car_id} was not found")
            if not car.is_available:
                raise HTTPException(409, "This vehicle is currently unavailable or still on rent")
            if maintenance_repository.has_active_for_car(db, car.id):
                raise HTTPException(409, "This vehicle has open maintenance and cannot be released")

            now = _utc_now_naive()
            reservation.driver_license_no = data.driver_license_no.strip().upper()
            reservation.odometer_out = data.odometer_out
            reservation.fuel_out = data.fuel_out
            reservation.checked_out_at = now
            if data.internal_note:
                reservation.internal_note = data.internal_note.strip()
            reservation.status = "on_rent"
            car.is_available = False
            car.status = "rented"

            if data.deposit_amount > 0:
                db.add(
                    Payment(
                        reservation_id=reservation.id,
                        amount=_money(data.deposit_amount),
                        method=data.deposit_method,
                        payment_type="deposit",
                        status="paid",
                        transaction_reference=f"DEP-{secrets.token_hex(4).upper()}",
                        notes="Security deposit collected at vehicle handover",
                        recorded_by_id=staff_id,
                        paid_at=now,
                    )
                )

            if data.initial_payment_amount > 0:
                pay_amount = _money(data.initial_payment_amount)
                grand_total = reservation.total_price + reservation.late_fee + reservation.damage_fee
                remaining = grand_total - reservation.amount_paid
                if pay_amount > remaining:
                    raise HTTPException(
                        422,
                        f"Initial payment ({pay_amount}) exceeds remaining balance ({remaining})",
                    )
                ref = (data.transaction_reference or "").strip() or f"PAY-{secrets.token_hex(4).upper()}"
                db.add(
                    Payment(
                        reservation_id=reservation.id,
                        amount=pay_amount,
                        method=data.initial_payment_method,
                        payment_type="rental",
                        status="paid",
                        transaction_reference=ref,
                        notes="Rental payment collected at vehicle handover",
                        recorded_by_id=staff_id,
                        paid_at=now,
                    )
                )
                reservation.amount_paid = _money(reservation.amount_paid or 0) + pay_amount

            self.sync_payment_status(reservation)
            db.commit()
            db.refresh(reservation)
            return reservation
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise

    def return_reservation(
        self, db: Session, reservation_id: int, data: ReservationReturn, staff_id: int
    ) -> Reservation:
        """Atomically inspect returned vehicle, compute late/damage fees, settle balance, and free car."""
        try:
            reservation = self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status != "on_rent":
                raise HTTPException(409, "Only active on-rent reservations can be returned")

            if reservation.odometer_out is not None and data.odometer_in < reservation.odometer_out:
                raise HTTPException(
                    422,
                    f"odometer_in ({data.odometer_in}) cannot be less than odometer_out ({reservation.odometer_out})",
                )

            car = self._lock_car(db, reservation.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {reservation.car_id} was not found")

            actual_return = data.actual_return_date or datetime.date.today()
            overdue_days = max(0, (actual_return - reservation.end_date).days)
            late_fee = overdue_days * car.price_per_day
            damage_fee = data.damage_fee + data.fuel_fee

            now = _utc_now_naive()
            reservation.odometer_in = data.odometer_in
            reservation.fuel_in = data.fuel_in
            reservation.late_fee = late_fee
            reservation.damage_fee = damage_fee
            reservation.returned_at = now
            if data.internal_note:
                reservation.internal_note = data.internal_note.strip()
            reservation.status = "completed"

            grand_total = reservation.total_price + late_fee + damage_fee
            if data.settlement_amount > 0:
                pay_amount = _money(data.settlement_amount)
                remaining = grand_total - _money(reservation.amount_paid or 0)
                if pay_amount > remaining:
                    raise HTTPException(
                        422,
                        f"Settlement amount ({pay_amount}) exceeds remaining balance ({remaining})",
                    )
                ref = (data.transaction_reference or "").strip() or f"PAY-{secrets.token_hex(4).upper()}"
                db.add(
                    Payment(
                        reservation_id=reservation.id,
                        amount=pay_amount,
                        method=data.settlement_method,
                        payment_type="rental",
                        status="paid",
                        transaction_reference=ref,
                        notes="Final settlement collected on vehicle return",
                        recorded_by_id=staff_id,
                        paid_at=now,
                    )
                )
                reservation.amount_paid = _money(reservation.amount_paid or 0) + pay_amount

            if data.refund_deposit:
                deposits_paid = sum(
                    (
                        p.amount
                        for p in db.scalars(
                            select(Payment).where(
                                Payment.reservation_id == reservation.id,
                                Payment.payment_type == "deposit",
                                Payment.status == "paid",
                            )
                        ).all()
                    ),
                    0,
                )
                deposits_refunded = sum(
                    (
                        p.amount
                        for p in db.scalars(
                            select(Payment).where(
                                Payment.reservation_id == reservation.id,
                                Payment.payment_type == "refund",
                                Payment.notes.ilike("%deposit%"),
                            )
                        ).all()
                    ),
                    0,
                )
                refundable_deposit = _money(deposits_paid - deposits_refunded)
                if refundable_deposit > 0:
                    db.add(
                        Payment(
                            reservation_id=reservation.id,
                            amount=refundable_deposit,
                            method=data.settlement_method,
                            payment_type="refund",
                            status="refunded",
                            transaction_reference=f"REF-{secrets.token_hex(4).upper()}",
                            notes="Security deposit refunded upon vehicle return",
                            recorded_by_id=staff_id,
                            paid_at=now,
                        )
                    )

            self.sync_payment_status(reservation)
            if maintenance_repository.has_active_for_car(db, car.id):
                car.is_available = False
                car.status = "maintenance"
            else:
                car.is_available = True
                car.status = "available"

            db.commit()
            db.refresh(reservation)
            return reservation
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise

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
