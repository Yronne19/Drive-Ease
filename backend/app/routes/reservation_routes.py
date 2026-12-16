import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.database.connection import get_db
from app.dependencies import get_current_user, require_staff
from app.models.user import User
from app.schemas.reservation import (
    ReceiptRead,
    ReservationCheckout,
    ReservationCreate,
    ReservationRead,
    ReservationReturn,
    ReservationTrack,
    ReservationUpdate,
)
from app.service.reservation_service import reservation_service

router = APIRouter(prefix="/reservations", tags=["Reservations"])
log = get_logger("reservations")


def _can_access(reservation, user: User) -> bool:
    return user.role in {"admin", "staff"} or reservation.customer_id == user.id


@router.post("", response_model=ReservationRead, status_code=status.HTTP_201_CREATED)
async def create_reservation(
    payload: ReservationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReservationRead:
    if payload.walk_in and current_user.role not in {"admin", "staff"}:
        raise HTTPException(403, "Only staff can create walk-in bookings")
    if (
        payload.customer_id
        and payload.customer_id != current_user.id
        and current_user.role not in {"admin", "staff"}
    ):
        raise HTTPException(403, "Customers may only create their own reservations")
    return await reservation_service.create_reservation(db, payload, current_user.id)


@router.get("", response_model=list[ReservationRead])
async def list_reservations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReservationRead]:
    owner_id = None if current_user.role in {"admin", "staff"} else current_user.id
    return await reservation_service.list_reservations(db, skip, limit, owner_id)


@router.get("/track/{reference}", response_model=ReservationTrack)
async def track_reservation(
    reference: str,
    db: AsyncSession = Depends(get_db),
) -> ReservationTrack:
    """Public booking tracker: check status and balance by receipt number."""
    return await reservation_service.track_by_reference(db, reference)


@router.get("/{reservation_id}/receipt", response_model=ReceiptRead)
async def get_receipt(
    reservation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReceiptRead:
    reservation = await reservation_service.get_reservation(db, reservation_id)
    if not _can_access(reservation, current_user):
        raise HTTPException(403, "You cannot access this receipt")
    return await reservation_service.build_receipt(db, reservation_id)


@router.get("/{reservation_id}", response_model=ReservationRead)
async def get_reservation(
    reservation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReservationRead:
    reservation = await reservation_service.get_reservation(db, reservation_id)
    if not _can_access(reservation, current_user):
        raise HTTPException(403, "You cannot access this reservation")
    return reservation


@router.put("/{reservation_id}", response_model=ReservationRead)
async def update_reservation(
    reservation_id: int,
    payload: ReservationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReservationRead:
    existing = await reservation_service.get_reservation(db, reservation_id)
    if not _can_access(existing, current_user):
        raise HTTPException(403, "You cannot update this reservation")
    if (
        current_user.role not in {"admin", "staff"}
        and (existing.status != "confirmed" or existing.start_date <= datetime.date.today())
    ):
        raise HTTPException(409, "Customers can only update future confirmed reservations")
    if current_user.role not in {"admin", "staff"} and existing.payment_status == "paid":
        raise HTTPException(409, "Paid reservations can no longer be edited")
    if payload.status is not None and current_user.role not in {"admin", "staff"}:
        raise HTTPException(403, "Only staff can change reservation status")
    return await reservation_service.update_reservation(db, reservation_id, payload)


@router.post("/{reservation_id}/checkout", response_model=ReservationRead)
async def checkout_reservation(
    reservation_id: int,
    payload: ReservationCheckout,
    db: AsyncSession = Depends(get_db),
    staff_user: User = Depends(require_staff),
) -> ReservationRead:
    return await reservation_service.checkout_reservation(db, reservation_id, payload, staff_user.id)


@router.post("/{reservation_id}/return", response_model=ReservationRead)
async def return_reservation(
    reservation_id: int,
    payload: ReservationReturn,
    db: AsyncSession = Depends(get_db),
    staff_user: User = Depends(require_staff),
) -> ReservationRead:
    return await reservation_service.return_reservation(db, reservation_id, payload, staff_user.id)


@router.delete("/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reservation(
    reservation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    existing = await reservation_service.get_reservation(db, reservation_id)
    if not _can_access(existing, current_user):
        raise HTTPException(403, "You cannot cancel this reservation")
    await reservation_service.cancel_reservation(db, reservation_id)
