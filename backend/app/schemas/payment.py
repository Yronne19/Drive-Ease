"""Pydantic schemas for payment transactions."""

from __future__ import annotations

import datetime
from typing import Annotated

from pydantic import BeforeValidator, BaseModel, ConfigDict, Field, computed_field

from app.schemas.reservation import ReservationRead
from app.schemas.user import UserRead
from app.utils.money import to_int_money

Money = Annotated[int, BeforeValidator(to_int_money)]


class PaymentCreate(BaseModel):
    reservation_id: int = Field(..., gt=0)
    amount: Money = Field(..., gt=0)
    method: str = Field(default="cash", pattern="^(cash|gcash|maya|bank_transfer|card)$")
    payment_type: str = Field(
        default="rental", pattern="^(rental|deposit|late_fee|damage_fee|refund)$"
    )
    transaction_reference: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=300)


class OnlinePaymentCreate(BaseModel):
    """Temporary static online payment (GCash or credit/debit card, no gateway)."""

    reservation_id: int = Field(..., gt=0)
    method: str = Field(..., pattern="^(gcash|card)$")
    gcash_phone: str | None = Field(default=None, max_length=30)
    card_number: str | None = Field(default=None, max_length=30)
    card_name: str | None = Field(default=None, max_length=100)
    card_expiry: str | None = Field(default=None, max_length=10)
    card_cvv: str | None = Field(default=None, max_length=5)


class PaymentRead(BaseModel):
    id: int
    reservation_id: int
    amount: int
    method: str
    payment_type: str
    status: str
    transaction_reference: str | None
    notes: str | None
    recorded_by_id: int | None
    paid_at: datetime.datetime | None
    created_at: datetime.datetime | None = None
    reservation: ReservationRead | None = None
    recorded_by: UserRead | None = None

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def reservation_reference(self) -> str:
        return self.reservation.reference if self.reservation else f"#{self.reservation_id}"

    @computed_field
    @property
    def customer_name(self) -> str:
        if self.reservation and self.reservation.customer:
            return self.reservation.customer.full_name
        if self.reservation and self.reservation.driver_name:
            return self.reservation.driver_name
        return "Guest"

    @computed_field
    @property
    def car_name(self) -> str:
        if self.reservation and self.reservation.car:
            return f"{self.reservation.car.brand} {self.reservation.car.model}".strip()
        return "—"


class PaymentSummary(BaseModel):
    total_collected: int
    pending_balance: int
    total_refunded: int
    deposits_held: int
    net_revenue: int
