import datetime
from typing import Annotated

from pydantic import BeforeValidator, BaseModel, ConfigDict, Field, computed_field

from app.core.config import SERVICE_CITY
from app.schemas.car import CarRead
from app.schemas.user import UserRead
from app.utils.money import to_int_money

Money = Annotated[int, BeforeValidator(to_int_money)]
# New fuel levels plus the legacy levels saved by older reservations.
FUEL_LEVEL_PATTERN = "^(Full Tank|5/6|4/6|3/6|2/6|1/6|Empty|Full|3/4|1/2|1/4)$"


class ReservationCreate(BaseModel):
    car_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1, le=50)
    start_date: datetime.date
    end_date: datetime.date
    pickup_time: str | None = Field(default=None, max_length=20)
    dropoff_time: str | None = Field(default=None, max_length=20)
    addons: list[str] = Field(default_factory=list)
    internal_note: str | None = Field(default=None, max_length=500)
    driver_name: str | None = Field(default=None, max_length=100)
    driver_phone: str | None = Field(default=None, max_length=30)
    driver_license_no: str | None = Field(default=None, max_length=50)
    customer_id: int | None = Field(default=None, gt=0)
    walk_in: bool = False


class ReservationUpdate(BaseModel):
    car_id: int | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, ge=1, le=50)
    start_date: datetime.date | None = None
    end_date: datetime.date | None = None
    pickup_time: str | None = Field(default=None, max_length=20)
    dropoff_time: str | None = Field(default=None, max_length=20)
    addons: list[str] | None = None
    internal_note: str | None = Field(default=None, max_length=500)
    driver_name: str | None = Field(default=None, max_length=100)
    driver_phone: str | None = Field(default=None, max_length=30)
    driver_license_no: str | None = Field(default=None, max_length=50)
    status: str | None = Field(default=None, pattern="^(confirmed|cancelled|on_rent|completed)$")


class ReservationCheckout(BaseModel):
    driver_license_no: str = Field(..., min_length=4, max_length=50)
    fuel_out: str = Field(default="Full Tank", pattern=FUEL_LEVEL_PATTERN)
    deposit_amount: Money = Field(default=0, ge=0)
    deposit_method: str = Field(default="cash", pattern="^(cash|gcash|card)$")
    initial_payment_amount: Money = Field(default=0, ge=0)
    initial_payment_method: str = Field(default="cash", pattern="^(cash|gcash|card)$")
    transaction_reference: str | None = Field(default=None, max_length=100)
    internal_note: str | None = Field(default=None, max_length=500)


class ReservationReturn(BaseModel):
    actual_return_date: datetime.date | None = None
    fuel_in: str = Field(default="Full Tank", pattern=FUEL_LEVEL_PATTERN)
    damage_fee: Money = Field(default=0, ge=0)
    fuel_fee: Money = Field(default=0, ge=0)
    late_return: bool = False
    late_minutes: int | None = Field(default=None, ge=0)
    late_hours: int | None = Field(default=None, ge=0)
    settlement_amount: Money = Field(default=0, ge=0)
    settlement_method: str = Field(default="cash", pattern="^(cash|gcash|card)$")
    transaction_reference: str | None = Field(default=None, max_length=100)
    refund_deposit: bool = False
    internal_note: str | None = Field(default=None, max_length=500)


class ReservationRead(BaseModel):
    id: int
    reference: str
    car_id: int
    quantity: int = 1
    customer_id: int
    start_date: datetime.date
    end_date: datetime.date
    total_price: int
    payment_status: str = "unpaid"
    amount_paid: int = 0
    late_fee: int = 0
    fuel_fee: int = 0
    damage_fee: int = 0
    late_minutes: int = 0
    pickup_time: str | None
    dropoff_time: str | None
    addons: list[str]
    internal_note: str | None
    driver_name: str | None
    driver_phone: str | None
    driver_license_no: str | None = None
    fuel_out: str | None = None
    fuel_in: str | None = None
    checked_out_at: datetime.datetime | None = None
    returned_at: datetime.datetime | None = None
    status: str
    created_at: datetime.datetime | None = None
    car: CarRead
    customer: UserRead
    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def pickup_city(self) -> str:
        """DriveEase has one handover point: Tagum City, Davao del Norte."""
        return SERVICE_CITY

    @computed_field
    @property
    def grand_total(self) -> int:
        return self.total_price + self.late_fee + self.fuel_fee + self.damage_fee

    @computed_field
    @property
    def balance_due(self) -> int:
        due = self.grand_total - self.amount_paid
        return max(0, due)


class ReceiptAddon(BaseModel):
    code: str
    name: str
    daily_price: int
    amount: int


class ReceiptPayment(BaseModel):
    id: int
    amount: int
    method: str
    payment_type: str
    status: str
    transaction_reference: str | None
    notes: str | None
    paid_at: datetime.datetime | None


class ReceiptRead(BaseModel):
    """Itemized receipt data for one reservation."""

    reference: str
    issued_at: datetime.datetime | None
    status: str
    payment_status: str
    customer_name: str
    customer_phone: str | None
    car_name: str
    plate_number: str
    start_date: datetime.date
    end_date: datetime.date
    pickup_time: str | None
    dropoff_time: str | None
    pickup_city: str = SERVICE_CITY
    days: int
    daily_rate: int
    base_amount: int
    addons: list[ReceiptAddon]
    addons_amount: int
    subtotal: int
    vat: int
    total_price: int
    late_fee: int
    fuel_fee: int = 0
    damage_fee: int
    late_minutes: int = 0
    grand_total: int
    amount_paid: int
    balance_due: int
    deposit_collected: int = 0
    deposit_deducted: int = 0
    deposit_refunded: int = 0
    additional_payment: int = 0
    payments: list[ReceiptPayment]


class ReservationTrack(BaseModel):
    """Public booking status lookup by reference (transactional tracking)."""

    reference: str
    status: str
    payment_status: str
    car_name: str
    start_date: datetime.date
    end_date: datetime.date
    pickup_time: str | None
    dropoff_time: str | None
    pickup_city: str = SERVICE_CITY
    total_price: int
    amount_paid: int
    balance_due: int


class DashboardOverview(BaseModel):
    upcoming_trips: int
    active_reservation: ReservationRead | None
    cars_available: int
    reward_points: int
    upcoming_reservations: list[ReservationRead]
