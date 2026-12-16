"""Transactional reservation business logic (Philippines rental rules)."""

from __future__ import annotations

import datetime
import secrets

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.car import Car
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.car_repositories import CarRepository
from app.repositories.maintenance_repositories import MaintenanceRepository
from app.repositories.payment_repositories import PaymentRepository
from app.repositories.reservation_repositories import ReservationRepository
from app.repositories.user_repositories import UserRepository
from app.schemas.reservation import (
    ReceiptAddon,
    ReceiptPayment,
    ReceiptRead,
    ReservationCheckout,
    ReservationCreate,
    ReservationReturn,
    ReservationTrack,
    ReservationUpdate,
)
from app.utils.availability import (
    active_maintenance_units,
    active_units_by_car,
    booked_units_for_range,
    car_available_units,
)
from app.utils.money import to_int_money

log = get_logger("reservations")

# Flat charge for every hour a vehicle is returned late.
LATE_FEE_PER_HOUR = 500
# Marks a rental payment taken out of the security deposit on return.
DEPOSIT_DEDUCTION_NOTE = "Deducted from security deposit on vehicle return"

reservation_repository = ReservationRepository()
car_repository = CarRepository()
user_repository = UserRepository()
maintenance_repository = MaintenanceRepository()
payment_repository = PaymentRepository()

ADDON_PRICES: dict[str, int] = {
    "child_seat": 250,
    "additional_driver": 350,
}
ADDON_NAMES: dict[str, str] = {
    "child_seat": "Child safety seat",
    "additional_driver": "Additional driver",
}
TAX_NUMERATOR = 112  # 100% + 12% Philippine VAT
TAX_DENOMINATOR = 100


def _utc_now_naive() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _money(value: object | None) -> int:
    return to_int_money(value)


class ReservationService:
    def _supports_row_lock(self, db: AsyncSession) -> bool:
        bind = db.get_bind()
        return bind is not None and bind.dialect.name != "sqlite"

    async def _lock_car(self, db: AsyncSession, car_id: int) -> Car | None:
        stmt = select(Car).where(Car.id == car_id)
        if self._supports_row_lock(db):
            stmt = stmt.with_for_update()
        return await db.scalar(stmt)

    async def _lock_reservation(self, db: AsyncSession, reservation_id: int) -> Reservation | None:
        stmt = select(Reservation).where(Reservation.id == reservation_id)
        if self._supports_row_lock(db):
            stmt = stmt.with_for_update()
        return await db.scalar(stmt)

    async def _require_car(self, db: AsyncSession, car_id: int, lock: bool = False) -> Car:
        car = await self._lock_car(db, car_id) if lock else await car_repository.get_by_id(db, car_id)
        if car is None:
            raise HTTPException(404, f"Car with id {car_id} was not found")
        status = str(car.status or "").strip().lower()
        if status in {"maintenance", "unavailable"} or (
            not car.is_available and status != "rented"
        ):
            label = "under maintenance" if status == "maintenance" else "not available"
            raise HTTPException(409, f"This car is currently {label} for booking")
        return car

    async def _require_customer(self, db: AsyncSession, customer_id: int):
        customer = await user_repository.get_by_id(db, customer_id)
        if customer is None or not customer.is_active:
            raise HTTPException(404, f"Customer with id {customer_id} was not found")
        return customer

    async def _walk_in_customer(self, db: AsyncSession, data: ReservationCreate) -> User:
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
        await db.flush()
        return guest

    def _validate_dates(self, start_date: datetime.date, end_date: datetime.date) -> int:
        if end_date < start_date:
            raise HTTPException(422, "end_date must be on or after start_date")
        return max(1, (end_date - start_date).days)

    def _calculate_total(
        self, car: Car, days: int, addons: list[str], quantity: int = 1
    ) -> int:
        unique_addons = sorted(set(addons))
        unknown = sorted(set(unique_addons) - ADDON_PRICES.keys())
        if unknown:
            raise HTTPException(422, f"Unknown add-on(s): {', '.join(unknown)}")
        daily_rate = car.price_per_day * max(1, int(quantity or 1))
        addon_daily = sum(ADDON_PRICES[item] for item in unique_addons)
        subtotal = days * (daily_rate + addon_daily)
        return (subtotal * TAX_NUMERATOR + TAX_DENOMINATOR // 2) // TAX_DENOMINATOR

    async def _check_overlap(
        self,
        db: AsyncSession,
        car_id: int,
        start_date: datetime.date,
        end_date: datetime.date,
        ignore_id: int | None = None,
        requested: int = 1,
        quantity: int | None = None,
    ) -> None:
        """Check that enough units of the car are free for these dates."""
        total_units = max(1, int(quantity if quantity is not None else 1))
        in_service = await active_maintenance_units(db, car_id)
        total_units = max(0, total_units - in_service)
        booked = await booked_units_for_range(
            db, car_id, start_date, end_date, ignore_id
        )
        remaining = max(0, total_units - booked)
        if requested > remaining:
            if remaining <= 0:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f"Car {car_id} is already fully booked for {start_date} to {end_date}",
                )
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Only {remaining} unit(s) of this car are available for {start_date} to {end_date}",
            )

    async def _refresh_car_status(self, db: AsyncSession, car: Car) -> None:
        """Set the car status from its open units and maintenance state."""
        status = str(car.status or "").strip().lower()
        if status == "unavailable":
            car.is_available = False
            return
        await db.flush()
        rented = (await active_units_by_car(db)).get(car.id, 0)
        in_service = await active_maintenance_units(db, car.id)
        total_units = max(1, int(car.quantity or 1))
        if in_service >= total_units:
            car.status = "maintenance"
            car.is_available = False
        elif rented + in_service >= total_units:
            car.status = "rented"
            car.is_available = False
        else:
            car.status = "available"
            car.is_available = True

    async def _ensure_unit_to_hand_over(
        self, db: AsyncSession, car: Car, reservation: Reservation
    ) -> None:
        """Make sure a unit of the car is on the lot for this handover."""
        if str(car.status or "").strip().lower() == "unavailable":
            raise HTTPException(409, "This vehicle is marked unavailable")
        total_units = max(1, int(car.quantity or 1))
        in_service = await active_maintenance_units(db, car.id)
        if in_service >= total_units:
            raise HTTPException(409, "This vehicle has open maintenance and cannot be released")
        out_now = await db.scalar(
            select(func.coalesce(func.sum(Reservation.quantity), 0)).where(
                Reservation.car_id == car.id,
                Reservation.status == "on_rent",
                Reservation.id != reservation.id,
            )
        )
        needed = max(1, int(reservation.quantity or 1))
        if int(out_now or 0) + in_service + needed > total_units:
            raise HTTPException(
                409, "This vehicle is still out on another rental and has not been returned"
            )

    @staticmethod
    async def deposit_held(
        db: AsyncSession, reservation_id: int, deposit_payments: list[Payment] | None = None
    ) -> int:
        """Deposit still held: collected, minus refunded, minus kept to cover charges."""
        if deposit_payments is None:
            deposit_payments = list(
                (
                    await db.scalars(
                        select(Payment).where(
                            Payment.reservation_id == reservation_id,
                            Payment.payment_type == "deposit",
                            Payment.status == "paid",
                        )
                    )
                ).all()
            )
        others = list(
            (
                await db.scalars(
                    select(Payment).where(
                        Payment.reservation_id == reservation_id,
                        Payment.payment_type.in_(("refund", "rental")),
                        Payment.notes.ilike("%deposit%"),
                    )
                )
            ).all()
        )
        collected = sum((p.amount for p in deposit_payments), 0)
        refunded = sum((p.amount for p in others if p.payment_type == "refund"), 0)
        deducted = sum(
            (p.amount for p in others if p.payment_type == "rental" and p.notes == DEPOSIT_DEDUCTION_NOTE),
            0,
        )
        return max(0, collected - refunded - deducted)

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

    async def list_reservations(
        self, db: AsyncSession, skip: int, limit: int, customer_id: int | None = None
    ) -> list[Reservation]:
        return await reservation_repository.get_all(db, skip, limit, customer_id)

    async def get_reservation(self, db: AsyncSession, reservation_id: int) -> Reservation:
        reservation = await reservation_repository.get_by_id(db, reservation_id)
        if reservation is None:
            raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
        return reservation

    async def create_reservation(
        self, db: AsyncSession, data: ReservationCreate, customer_id: int
    ) -> Reservation:
        if data.walk_in:
            target_customer_id = (await self._walk_in_customer(db, data)).id
        else:
            target_customer_id = data.customer_id or customer_id
            await self._require_customer(db, target_customer_id)
        if data.start_date < datetime.date.today():
            raise HTTPException(422, "start_date cannot be in the past")
        days = self._validate_dates(data.start_date, data.end_date)

        try:
            car = await self._require_car(db, data.car_id, lock=True)
            requested = max(1, int(data.quantity or 1))
            await self._check_overlap(
                db, data.car_id, data.start_date, data.end_date,
                requested=requested, quantity=car.quantity,
            )
            values = data.model_dump(exclude={"customer_id", "walk_in"})
            values["quantity"] = requested
            if (values.get("driver_name") or "").strip():
                values["driver_name"] = " ".join(values["driver_name"].split())
            if values.get("driver_license_no"):
                values["driver_license_no"] = values["driver_license_no"].strip().upper() or None
            values.update(
                customer_id=target_customer_id,
                total_price=self._calculate_total(car, days, data.addons, requested),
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
            await db.commit()
            await db.refresh(reservation)
            log.info(
                "Reservation created id=%s ref=%s car=%s customer=%s total=%s days=%s",
                reservation.id, reservation.reference, reservation.car_id,
                reservation.customer_id, reservation.total_price, days,
            )
            return reservation
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to create reservation for car %s", data.car_id)
            raise

    async def update_reservation(
        self, db: AsyncSession, reservation_id: int, data: ReservationUpdate
    ) -> Reservation:
        try:
            reservation = await self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status == "cancelled":
                raise HTTPException(409, "A cancelled reservation can no longer be updated")

            changes = data.model_dump(exclude_unset=True)
            car_id = changes.get("car_id", reservation.car_id)
            start_date = changes.get("start_date", reservation.start_date)
            end_date = changes.get("end_date", reservation.end_date)

            if (
                reservation.status not in {"on_rent", "completed"}
                and ("start_date" in changes or "end_date" in changes)
                and start_date < datetime.date.today()
            ):
                raise HTTPException(422, "start_date cannot be in the past")
            days = self._validate_dates(start_date, end_date)

            car = await self._lock_car(db, car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {car_id} was not found")
            old_car_id = reservation.car_id
            if car_id != old_car_id:
                car_state = str(car.status or "").strip().lower()
                if car_state in {"maintenance", "unavailable"} or (
                    not car.is_available and car_state != "rented"
                ):
                    raise HTTPException(409, "The selected replacement vehicle is not available")

            addons = changes.get("addons", reservation.addons or [])
            quantity = int(changes.get("quantity", reservation.quantity) or 1)
            if quantity < 1:
                raise HTTPException(422, "quantity must be at least 1")
            changes["quantity"] = quantity
            if any(k in changes for k in ("car_id", "start_date", "end_date", "addons", "quantity")):
                changes["total_price"] = self._calculate_total(car, days, addons, quantity)
            if "addons" in changes and changes["addons"] is not None:
                changes["addons"] = sorted(set(changes["addons"]))

            scheduling_changed = any(
                key in changes for key in ("car_id", "start_date", "end_date", "quantity")
            )
            if (
                scheduling_changed
                and reservation.status != "completed"
                and changes.get("status") != "cancelled"
            ):
                await self._check_overlap(
                    db, car_id, start_date, end_date, reservation.id,
                    requested=quantity, quantity=car.quantity,
                )

            new_status = changes.get("status")
            if new_status == "on_rent":
                if reservation.status != "confirmed":
                    raise HTTPException(409, "Only confirmed reservations can move to on_rent")
                await self._ensure_unit_to_hand_over(db, car, reservation)
                if not reservation.checked_out_at:
                    reservation.checked_out_at = _utc_now_naive()
            elif new_status == "completed":
                if reservation.status != "on_rent":
                    raise HTTPException(409, "Only active rentals can be marked completed")
                if not reservation.returned_at:
                    reservation.returned_at = _utc_now_naive()

            for field, value in changes.items():
                setattr(reservation, field, value)
            self.sync_payment_status(reservation)
            # Refresh after the changes are applied, so the count sees them.
            await self._refresh_car_status(db, car)
            if car_id != old_car_id:
                old_car = await self._lock_car(db, old_car_id)
                if old_car is not None:
                    await self._refresh_car_status(db, old_car)
            await db.commit()
            await db.refresh(reservation)
            log.info(
                "Reservation updated id=%s ref=%s status=%s total=%s",
                reservation.id, reservation.reference, reservation.status, reservation.total_price,
            )
            return reservation
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to update reservation %s", reservation_id)
            raise

    async def checkout_reservation(
        self, db: AsyncSession, reservation_id: int, data: ReservationCheckout, staff_id: int
    ) -> Reservation:
        """Atomically hand over a vehicle, lock availability, and record deposit/payment."""
        try:
            reservation = await self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status != "confirmed":
                raise HTTPException(409, "Only confirmed reservations can be checked out")

            car = await self._lock_car(db, reservation.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {reservation.car_id} was not found")
            await self._ensure_unit_to_hand_over(db, car, reservation)

            now = _utc_now_naive()
            reservation.driver_license_no = data.driver_license_no.strip().upper()
            reservation.fuel_out = data.fuel_out
            reservation.checked_out_at = now
            if data.internal_note:
                reservation.internal_note = data.internal_note.strip()
            reservation.status = "on_rent"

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
                remaining = grand_total - _money(reservation.amount_paid or 0)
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
            await self._refresh_car_status(db, car)
            await db.commit()
            await db.refresh(reservation)
            log.info(
                "Vehicle checked out reservation=%s ref=%s car=%s staff=%s",
                reservation.id, reservation.reference, car.plate_number, staff_id,
            )
            return reservation
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to check out reservation %s", reservation_id)
            raise

    async def return_reservation(
        self, db: AsyncSession, reservation_id: int, data: ReservationReturn, staff_id: int
    ) -> Reservation:
        """Atomically inspect returned vehicle, compute late/damage fees, settle balance, and free car."""
        try:
            reservation = await self._lock_reservation(db, reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {reservation_id} was not found")
            if reservation.status != "on_rent":
                raise HTTPException(409, "Only active on-rent reservations can be returned")

            car = await self._lock_car(db, reservation.car_id)
            if car is None:
                raise HTTPException(404, f"Car with id {reservation.car_id} was not found")

            actual_return = data.actual_return_date or datetime.date.today()
            overdue_days = max(0, (actual_return - reservation.end_date).days)
            if data.late_hours is not None:
                late_fee = (
                    _money(data.late_hours * LATE_FEE_PER_HOUR)
                    if data.late_return
                    else 0
                )
            else:
                late_fee = overdue_days * car.price_per_day
            damage_fee = data.damage_fee + data.fuel_fee

            now = _utc_now_naive()
            reservation.fuel_in = data.fuel_in
            reservation.late_fee = late_fee
            reservation.damage_fee = damage_fee
            reservation.returned_at = now
            if data.internal_note:
                reservation.internal_note = data.internal_note.strip()
            reservation.status = "completed"

            grand_total = reservation.total_price + late_fee + damage_fee
            remaining = grand_total - _money(reservation.amount_paid or 0)
            deposit_payments = list(
                (
                    await db.scalars(
                        select(Payment).where(
                            Payment.reservation_id == reservation.id,
                            Payment.payment_type == "deposit",
                            Payment.status == "paid",
                        )
                    )
                ).all()
            )
            deposit_held = _money(
                await self.deposit_held(db, reservation.id, deposit_payments)
            )

            deduction = _money(data.deposit_deduction)
            if deduction > deposit_held:
                raise HTTPException(
                    422,
                    f"Deposit deduction ({deduction}) exceeds the deposit held ({deposit_held})",
                )
            if deduction + _money(data.settlement_amount) > max(0, remaining):
                raise HTTPException(
                    422,
                    f"Deposit deduction plus settlement ({deduction + _money(data.settlement_amount)}) "
                    f"exceeds remaining balance ({max(0, remaining)})",
                )

            if deduction > 0:
                db.add(
                    Payment(
                        reservation_id=reservation.id,
                        amount=deduction,
                        method=deposit_payments[-1].method if deposit_payments else "cash",
                        payment_type="rental",
                        status="paid",
                        transaction_reference=f"DED-{secrets.token_hex(4).upper()}",
                        notes=DEPOSIT_DEDUCTION_NOTE,
                        recorded_by_id=staff_id,
                        paid_at=now,
                    )
                )
                reservation.amount_paid = _money(reservation.amount_paid or 0) + deduction

            if data.settlement_amount > 0:
                pay_amount = _money(data.settlement_amount)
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
                refundable_deposit = _money(deposit_held - deduction)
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
            car.is_available = True
            await self._refresh_car_status(db, car)

            await db.commit()
            await db.refresh(reservation)
            log.info(
                "Vehicle returned reservation=%s ref=%s car=%s late_fee=%s damage_fee=%s paid=%s",
                reservation.id, reservation.reference, car.plate_number,
                late_fee, damage_fee, reservation.amount_paid,
            )
            return reservation
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to return reservation %s", reservation_id)
            raise

    async def cancel_reservation(self, db: AsyncSession, reservation_id: int) -> None:
        reservation = await self.get_reservation(db, reservation_id)
        if reservation.status == "cancelled":
            return
        if reservation.status in {"on_rent", "completed"}:
            raise HTTPException(409, "This reservation can no longer be cancelled")
        if reservation.start_date <= datetime.date.today():
            raise HTTPException(409, "A reservation that has started can no longer be cancelled")
        reservation.status = "cancelled"
        car = await self._lock_car(db, reservation.car_id)
        if car is not None:
            await self._refresh_car_status(db, car)
        await db.commit()
        log.info("Reservation cancelled id=%s ref=%s", reservation.id, reservation.reference)

    async def delete_reservation(self, db: AsyncSession, reservation_id: int) -> None:
        reservation = await self.get_reservation(db, reservation_id)
        await reservation_repository.delete(db, reservation)
        log.info("Reservation deleted ref=%s", reservation.reference)

    async def build_receipt(self, db: AsyncSession, reservation_id: int) -> ReceiptRead:
        """Itemized receipt totals for one reservation and its payment history."""
        reservation = await self.get_reservation(db, reservation_id)
        payments = await payment_repository.get_for_reservation(db, reservation.id)
        days = self._validate_dates(reservation.start_date, reservation.end_date)
        car = reservation.car
        daily_rate = car.price_per_day if car else 0
        base_amount = daily_rate * days
        addons: list[ReceiptAddon] = []
        for code in reservation.addons or []:
            if code in ADDON_PRICES:
                addons.append(
                    ReceiptAddon(
                        code=code,
                        name=ADDON_NAMES.get(code, code),
                        daily_price=ADDON_PRICES[code],
                        amount=ADDON_PRICES[code] * days,
                    )
                )
        addons_amount = sum(item.amount for item in addons)
        subtotal = base_amount + addons_amount
        total_price = _money(reservation.total_price)
        grand_total = total_price + _money(reservation.late_fee) + _money(reservation.damage_fee)
        amount_paid = _money(reservation.amount_paid)
        return ReceiptRead(
            reference=reservation.reference,
            issued_at=reservation.created_at,
            status=reservation.status,
            payment_status=reservation.payment_status,
            customer_name=reservation.customer.full_name if reservation.customer else (reservation.driver_name or "Guest"),
            customer_phone=reservation.driver_phone or (reservation.customer.phone if reservation.customer else None),
            car_name=f"{car.brand} {car.model}".strip() if car else "Vehicle",
            plate_number=car.plate_number if car else "",
            start_date=reservation.start_date,
            end_date=reservation.end_date,
            pickup_time=reservation.pickup_time,
            dropoff_time=reservation.dropoff_time,
            days=days,
            daily_rate=_money(daily_rate),
            base_amount=_money(base_amount),
            addons=addons,
            addons_amount=_money(addons_amount),
            subtotal=_money(subtotal),
            vat=_money(max(0, total_price - subtotal)),
            total_price=total_price,
            late_fee=_money(reservation.late_fee),
            damage_fee=_money(reservation.damage_fee),
            grand_total=_money(grand_total),
            amount_paid=amount_paid,
            balance_due=_money(max(0, grand_total - amount_paid)),
            payments=[
                ReceiptPayment(
                    id=p.id,
                    amount=_money(p.amount),
                    method=p.method,
                    payment_type=p.payment_type,
                    status=p.status,
                    transaction_reference=p.transaction_reference,
                    notes=p.notes,
                    paid_at=p.paid_at,
                )
                for p in payments
            ],
        )

    async def track_by_reference(self, db: AsyncSession, reference: str) -> ReservationTrack:
        """Public booking tracker: look up one reservation by its receipt number."""
        clean = reference.strip().upper()
        reservation = await reservation_repository.get_by_reference(db, clean)
        if reservation is None:
            raise HTTPException(404, f"No reservation found for reference {clean}")
        car = reservation.car
        grand_total = _money(reservation.total_price) + _money(reservation.late_fee) + _money(reservation.damage_fee)
        paid = _money(reservation.amount_paid)
        return ReservationTrack(
            reference=reservation.reference,
            status=reservation.status,
            payment_status=reservation.payment_status,
            car_name=f"{car.brand} {car.model}".strip() if car else "Vehicle",
            start_date=reservation.start_date,
            end_date=reservation.end_date,
            pickup_time=reservation.pickup_time,
            dropoff_time=reservation.dropoff_time,
            total_price=_money(reservation.total_price),
            amount_paid=paid,
            balance_due=_money(max(0, grand_total - paid)),
        )


reservation_service = ReservationService()
