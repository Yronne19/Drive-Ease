"""Pydantic schemas for vehicle maintenance records."""

from __future__ import annotations

import datetime
from typing import Annotated

from pydantic import BeforeValidator, BaseModel, ConfigDict, Field

from app.schemas.car import CarRead
from app.utils.money import to_int_money

Money = Annotated[int, BeforeValidator(to_int_money)]


class MaintenanceCreate(BaseModel):
    car_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=2, max_length=120)
    quantity: int = Field(default=1, ge=1)
    description: str | None = Field(default=None, max_length=500)
    cost: Money = Field(default=0, ge=0)
    status: str = Field(default="open", pattern="^(open|in_progress|completed)$")
    started_at: datetime.date | None = None


class MaintenanceUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=120)
    quantity: int | None = Field(default=None, ge=1)
    description: str | None = Field(default=None, max_length=500)
    cost: Money | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(open|in_progress|completed)$")
    completed_at: datetime.date | None = None


class MaintenanceRead(BaseModel):
    id: int
    car_id: int
    title: str
    quantity: int = 1
    description: str | None
    cost: int
    status: str
    started_at: datetime.date | None = None
    completed_at: datetime.date | None = None
    created_at: datetime.datetime | None = None
    car: CarRead | None = None

    model_config = ConfigDict(from_attributes=True)
