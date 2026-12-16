"""API endpoints for payment ledger transactions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.payment import (
    OnlinePaymentCreate,
    PaymentCreate,
    PaymentRead,
    PaymentSummary,
)
from app.service.payment_service import payment_service

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("", response_model=list[PaymentRead])
async def list_payments(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    reservation_id: int | None = Query(default=None, gt=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PaymentRead]:
    if current_user.role == "staff" and reservation_id is None:
        raise HTTPException(
            status_code=403,
            detail="Staff accounts can only view payments for one reservation",
        )
    customer_id = None if current_user.role in {"admin", "staff"} else current_user.id
    return await payment_service.list_payments(db, skip, limit, customer_id, reservation_id)


@router.get("/summary", response_model=PaymentSummary)
async def payment_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentSummary:
    if current_user.role == "staff":
        raise HTTPException(
            status_code=403,
            detail="Payment summary is not available to staff accounts",
        )
    customer_id = None if current_user.role == "admin" else current_user.id
    return await payment_service.get_summary(db, customer_id)


@router.post("", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payload: PaymentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentRead:
    if current_user.role == "staff":
        raise HTTPException(
            status_code=403,
            detail="Staff accounts can only manage reservations and vehicle returns",
        )
    return await payment_service.record_payment(db, payload, current_user)


@router.post("/online", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
async def pay_online(
    payload: OnlinePaymentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentRead:
    """Desk cash payment or static demo online payment (GCash / Credit Card). No gateway."""
    return await payment_service.pay_online(db, payload, current_user)
