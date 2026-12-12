import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.car import CarRead
from app.schemas.user import UserRead


class ReservationCreate(BaseModel):
    car_id: int = Field(..., gt=0)
    start_date: datetime.date
    end_date: datetime.date
    pickup_location: str = Field(..., min_length=2, max_length=100)
    dropoff_location: str = Field(..., min_length=2, max_length=100)
    pickup_time: str | None = Field(default=None, max_length=20)
    dropoff_time: str | None = Field(default=None, max_length=20)
    addons: list[str] = Field(default_factory=list)
    internal_note: str | None = Field(default=None, max_length=500)
    driver_name: str | None = Field(default=None, max_length=100)
    driver_phone: str | None = Field(default=None, max_length=30)
    customer_id: int | None = Field(default=None, gt=0)


class ReservationUpdate(BaseModel):
    car_id: int | None = Field(default=None, gt=0)
    start_date: datetime.date | None = None
    end_date: datetime.date | None = None
    pickup_location: str | None = Field(default=None, min_length=2, max_length=100)
    dropoff_location: str | None = Field(default=None, min_length=2, max_length=100)
    pickup_time: str | None = Field(default=None, max_length=20)
    dropoff_time: str | None = Field(default=None, max_length=20)
    addons: list[str] | None = None
    internal_note: str | None = Field(default=None, max_length=500)
    driver_name: str | None = Field(default=None, max_length=100)
    driver_phone: str | None = Field(default=None, max_length=30)
    status: str | None = Field(default=None, pattern="^(confirmed|cancelled|on_rent|completed)$")


class ReservationRead(BaseModel):
    id: int
    reference: str
    car_id: int
    customer_id: int
    start_date: datetime.date
    end_date: datetime.date
    total_price: float
    pickup_location: str
    dropoff_location: str
    pickup_time: str | None
    dropoff_time: str | None
    addons: list[str]
    internal_note: str | None
    driver_name: str | None
    driver_phone: str | None
    status: str
    created_at: datetime.datetime | None = None
    car: CarRead
    customer: UserRead
    model_config = ConfigDict(from_attributes=True)


class DashboardOverview(BaseModel):
    upcoming_trips: int
    active_reservation: ReservationRead | None
    cars_available: int
    reward_points: int
    upcoming_reservations: list[ReservationRead]
