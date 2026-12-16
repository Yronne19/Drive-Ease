"""Transactional payment ledger service."""

from __future__ import annotations

import datetime
import re
import secrets

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.payment_repositories import PaymentRepository
from app.schemas.payment import OnlinePaymentCreate, PaymentCreate, PaymentSummary
from app.service.reservation_service import DEPOSIT_DEDUCTION_NOTE, ReservationService
from app.utils.money import to_int_money

log = get_logger("payments")
payment_repository = PaymentRepository()

METHOD_LABELS = {
    "cash": "Cash",
    "gcash": "GCash",
    "maya": "Maya",
    "bank_transfer": "Bank transfer",
    "card": "Credit / Debit card",
}


def _money(value: object | None) -> int:
    return to_int_money(value)


def _utc_now_naive() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _digits(value: str | None) -> str:
    return "".join(ch for ch in (value or "") if ch.isdigit())


class PaymentService:
    async def list_payments(
        self,
        db: AsyncSession,
        skip: int,
        limit: int,
        customer_id: int | None = None,
        reservation_id: int | None = None,
    ) -> list[Payment]:
        return await payment_repository.get_all(db, skip, limit, customer_id, reservation_id)

    async def get_summary(self, db: AsyncSession, customer_id: int | None = None) -> PaymentSummary:
        payments_stmt = select(Payment)
        reservations_stmt = select(Reservation)
        if customer_id is not None:
            payments_stmt = payments_stmt.join(Payment.reservation).where(
                Reservation.customer_id == customer_id
            )
            reservations_stmt = reservations_stmt.where(Reservation.customer_id == customer_id)

        payments = list((await db.scalars(payments_stmt)).unique().all())
        reservations = list((await db.scalars(reservations_stmt)).unique().all())

        total_collected = sum(
            (
                p.amount
                for p in payments
                if p.status == "paid" and p.payment_type in {"rental", "late_fee", "damage_fee"}
            ),
            0,
        )
        deposits_collected = sum(
            (
                p.amount
                for p in payments
                if p.status == "paid" and p.payment_type == "deposit"
            ),
            0,
        )
        total_refunded = sum(
            (
                p.amount
                for p in payments
                if p.payment_type == "refund" or p.status == "refunded"
            ),
            0,
        )
        deposit_refunds = sum(
            (
                p.amount
                for p in payments
                if p.payment_type == "refund" and p.notes and "deposit" in p.notes.lower()
            ),
            0,
        )
        rental_refunds = total_refunded - deposit_refunds
        # Deposit kept to cover return charges is already counted as rental income.
        deposit_deductions = sum(
            (
                p.amount
                for p in payments
                if p.payment_type == "rental" and p.notes == DEPOSIT_DEDUCTION_NOTE
            ),
            0,
        )
        pending_balance = 0
        for res in reservations:
            if res.status == "cancelled":
                continue
            grand_total = res.total_price + res.late_fee + res.damage_fee
            due = grand_total - _money(res.amount_paid or 0)
            if due > 0:
                pending_balance += due

        return PaymentSummary(
            total_collected=_money(total_collected),
            pending_balance=_money(pending_balance),
            total_refunded=_money(total_refunded),
            deposits_held=_money(max(0, deposits_collected - deposit_refunds - deposit_deductions)),
            net_revenue=_money(total_collected - rental_refunds),
        )

    async def _lock_reservation(self, db: AsyncSession, reservation_id: int) -> Reservation | None:
        stmt = select(Reservation).where(Reservation.id == reservation_id)
        bind = db.get_bind()
        if bind is not None and bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        return await db.scalar(stmt)

    async def record_payment(
        self, db: AsyncSession, data: PaymentCreate, current_user: User
    ) -> Payment:
        is_staff = current_user.role in {"admin", "staff"}
        try:
            reservation = await self._lock_reservation(db, data.reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {data.reservation_id} was not found")

            if not is_staff and reservation.customer_id != current_user.id:
                raise HTTPException(403, "You can only pay for your own reservations")
            if not is_staff and data.payment_type == "refund":
                raise HTTPException(403, "Only staff can issue refunds")
            if not is_staff and data.method == "cash":
                raise HTTPException(403, "Cash payments must be recorded at the rental desk")

            amount = _money(data.amount)
            ref = (data.transaction_reference or "").strip() or (
                f"{'REF' if data.payment_type == 'refund' else 'PAY'}-{secrets.token_hex(4).upper()}"
            )
            if await payment_repository.get_by_reference(db, ref) is not None:
                raise HTTPException(409, f"Transaction reference {ref} is already recorded")

            now = _utc_now_naive()
            if data.payment_type == "refund":
                paid_so_far = _money(reservation.amount_paid or 0)
                deposits_paid = sum(
                    (
                        p.amount
                        for p in (
                            await db.scalars(
                                select(Payment).where(
                                    Payment.reservation_id == reservation.id,
                                    Payment.payment_type == "deposit",
                                    Payment.status == "paid",
                                )
                            )
                        ).all()
                    ),
                    0,
                )
                refunded_already = sum(
                    (
                        p.amount
                        for p in (
                            await db.scalars(
                                select(Payment).where(
                                    Payment.reservation_id == reservation.id,
                                    Payment.payment_type == "refund",
                                )
                            )
                        ).all()
                    ),
                    0,
                )
                refundable_cap = _money(paid_so_far + deposits_paid - refunded_already)
                if amount > refundable_cap:
                    raise HTTPException(
                        422,
                        f"Refund amount ({amount}) exceeds refundable total ({refundable_cap})",
                    )
                payment = Payment(
                    reservation_id=reservation.id,
                    amount=amount,
                    method=data.method,
                    payment_type="refund",
                    status="refunded",
                    transaction_reference=ref,
                    notes=(data.notes or "Refund issued").strip(),
                    recorded_by_id=current_user.id,
                    paid_at=now,
                )
                if reservation.status == "cancelled" and paid_so_far > 0:
                    reservation.amount_paid = _money(max(0, paid_so_far - amount))
                    reservation.payment_status = "refunded"
            else:
                if reservation.status == "cancelled":
                    raise HTTPException(409, "Cannot record payment on a cancelled reservation")
                if data.payment_type in {"rental", "late_fee", "damage_fee"}:
                    grand_total = reservation.total_price + reservation.late_fee + reservation.damage_fee
                    remaining = _money(grand_total - _money(reservation.amount_paid or 0))
                    if amount > remaining:
                        raise HTTPException(
                            422,
                            f"Payment ({amount}) exceeds remaining balance ({remaining})",
                        )
                    reservation.amount_paid = _money(reservation.amount_paid or 0) + amount
                    ReservationService.sync_payment_status(reservation)

                payment = Payment(
                    reservation_id=reservation.id,
                    amount=amount,
                    method=data.method,
                    payment_type=data.payment_type,
                    status="paid",
                    transaction_reference=ref,
                    notes=(data.notes or "").strip() or None,
                    recorded_by_id=current_user.id,
                    paid_at=now,
                )

            db.add(payment)
            await db.commit()
            await db.refresh(payment)
            log.info(
                "Payment recorded id=%s reservation=%s type=%s method=%s amount=%s ref=%s",
                payment.id, reservation.reference, payment.payment_type,
                payment.method, payment.amount, payment.transaction_reference,
            )
            return payment
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to record payment for reservation %s", data.reservation_id)
            raise

    async def pay_online(
        self, db: AsyncSession, data: OnlinePaymentCreate, current_user: User
    ) -> Payment:
        """Counter payment (cash, staff/admin only) or static online payment (GCash or card)."""
        is_staff = current_user.role in {"admin", "staff"}
        # Validate the payment details before touching the database.
        if data.method == "cash":
            if not is_staff:
                raise HTTPException(403, "Cash payments must be recorded at the rental desk")
            note = "Cash payment recorded at the rental desk"
        elif data.method == "gcash":
            phone = _digits(data.gcash_phone)
            if not re.fullmatch(r"09\d{9}", phone):
                raise HTTPException(422, "Enter a valid GCash mobile number (09XXXXXXXXX).")
            note = "Static online payment via GCash (demo, no gateway)"
        elif data.method == "card":
            number = _digits(data.card_number)
            if not (13 <= len(number) <= 19):
                raise HTTPException(422, "Enter a valid card number (13 to 19 digits).")
            if len((data.card_name or "").strip()) < 2:
                raise HTTPException(422, "Enter the name on the card.")
            if not re.fullmatch(r"(0[1-9]|1[0-2])/\d{2}", (data.card_expiry or "").strip()):
                raise HTTPException(422, "Enter the card expiry date as MM/YY.")
            if not re.fullmatch(r"\d{3,4}", _digits(data.card_cvv)):
                raise HTTPException(422, "Enter the 3-digit CVV.")
            note = (
                "Static online payment via credit/debit card "
                f"(demo, no gateway, card ending {number[-4:]})"
            )
        else:
            raise HTTPException(422, "Unsupported payment method")

        try:
            reservation = await self._lock_reservation(db, data.reservation_id)
            if reservation is None:
                raise HTTPException(404, f"Reservation with id {data.reservation_id} was not found")
            if not is_staff and reservation.customer_id != current_user.id:
                raise HTTPException(403, "You can only pay for your own reservations")
            if reservation.status == "cancelled":
                raise HTTPException(409, "Cannot pay for a cancelled reservation")

            grand_total = reservation.total_price + reservation.late_fee + reservation.damage_fee
            balance = max(0, _money(grand_total - _money(reservation.amount_paid or 0)))
            if balance <= 0:
                raise HTTPException(409, "This reservation is already fully paid")

            ref = f"DEMO-{secrets.token_hex(4).upper()}"
            while await payment_repository.get_by_reference(db, ref) is not None:
                ref = f"DEMO-{secrets.token_hex(4).upper()}"

            now = _utc_now_naive()
            payment = Payment(
                reservation_id=reservation.id,
                amount=_money(balance),
                method=data.method,
                payment_type="rental",
                status="paid",
                transaction_reference=ref,
                notes=note,
                recorded_by_id=current_user.id,
                paid_at=now,
            )
            reservation.amount_paid = _money(reservation.amount_paid or 0) + _money(balance)
            ReservationService.sync_payment_status(reservation)
            db.add(payment)
            await db.commit()
            await db.refresh(payment)
            log.info(
                "Online demo payment id=%s reservation=%s method=%s amount=%s ref=%s",
                payment.id, reservation.reference, data.method, payment.amount, ref,
            )
            return payment
        except HTTPException:
            await db.rollback()
            raise
        except Exception:
            await db.rollback()
            log.exception("Failed to process online payment for reservation %s", data.reservation_id)
            raise


payment_service = PaymentService()
