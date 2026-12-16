import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.car import Car
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import DashboardOverview

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverview)
async def overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardOverview:
    today = datetime.date.today()
    owner_filter = (
        Reservation.customer_id == current_user.id
        if current_user.role not in {"admin", "staff"}
        else True
    )
    active = await db.scalar(
        select(Reservation)
        .where(
            owner_filter,
            Reservation.status.in_(["confirmed", "on_rent"]),
            Reservation.start_date <= today,
            Reservation.end_date >= today,
        )
        .order_by(Reservation.start_date)
    )
    upcoming = list(
        (
            await db.scalars(
                select(Reservation)
                .where(
                    owner_filter,
                    Reservation.status != "cancelled",
                    Reservation.start_date >= today,
                )
                .order_by(Reservation.start_date)
                .limit(10)
            )
        ).unique().all()
    )
    upcoming_count = await db.scalar(
        select(func.count(Reservation.id)).where(
            owner_filter,
            Reservation.status != "cancelled",
            Reservation.start_date >= today,
        )
    ) or 0
    cars_available = await db.scalar(
        select(func.count(Car.id)).where(Car.is_available.is_(True))
    ) or 0
    points = await db.scalar(
        select(func.coalesce(func.sum(Reservation.total_price), 0)).where(
            Reservation.customer_id == current_user.id,
            Reservation.status != "cancelled",
        )
    ) or 0
    return DashboardOverview(
        upcoming_trips=int(upcoming_count),
        active_reservation=active,
        cars_available=int(cars_available),
        reward_points=int(points) // 10,
        upcoming_reservations=upcoming,
    )
