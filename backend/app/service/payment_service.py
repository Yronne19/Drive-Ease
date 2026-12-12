"""Transactional payment ledger service."""

from __future__ import annotations

import datetime
import secrets

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.payment_repositories import PaymentRepository
from app.schemas.payment import PaymentCreate, PaymentSummary
from app.service.reservation_service import ReservationService
from app.utils.money import to_int_money

payment_repository = PaymentRepository()


def _money(value: object | None) -> int:
    return to_int_money(value)


def _utc_now_naive() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


class PaymentService:
    def list_payments(
        self,
        db: Session,
        skip: int,
        limit: int,
        customer_id: int | None = None,
        reservation_id: int | None = None,
    ) -> list[Payment]:
        return payment_repository.get_all(db, skip, limit, customer_id, reservation_id)

    def get_summary(self, db: Session, customer_id: int | None = None) -> PaymentSummary:
        payments_stmt = select(Payment)
        reservations_stmt = select(Reservation)
        if customer_id is not None:
            payments_stmt = payments_stmt.join(Payment.reservation).where(
                Reservation.customer_id == customer_id
            )
            reservations_stmt = reservations_stmt.where(Reservation.customer_id == customer_id)

        payments = list(db.scalars(payments_stmt).all())
        reservations = list(db.scalars(reservations_stmt).all())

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
            deposits_held=_money(max(0, deposits_collected - deposit_refunds)),
            net_revenue=_money(total_collected - rental_refunds),
        )

    def record_payment(
        self, db: Session, data: PaymentCreate, current_user: User
    ) -> Payment:
        is_staff = current_user.role in {"admin", "staff"}
        try:
            bind = db.get_bind()
            stmt = select(Reservation).where(Reservation.id == data.reservation_id)
            if bind is not None and bind.dialect.name != "sqlite":
                stmt = stmt.with_for_update()
            reservation = db.scalar(stmt)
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
            if payment_repository.get_by_reference(db, ref) is not None:
                raise HTTPException(409, f"Transaction reference {ref} is already recorded")

            now = _utc_now_naive()
            if data.payment_type == "refund":
                paid_so_far = _money(reservation.amount_paid or 0)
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
                refunded_already = sum(
                    (
                        p.amount
                        for p in db.scalars(
                            select(Payment).where(
                                Payment.reservation_id == reservation.id,
                                Payment.payment_type == "refund",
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
            db.commit()
            db.refresh(payment)
            return payment
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise


payment_service = PaymentService()
