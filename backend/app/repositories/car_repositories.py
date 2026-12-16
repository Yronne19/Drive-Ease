import datetime

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.car import Car
from app.schemas.car import CarCreate, CarUpdate


class CarRepository:
    async def get_all(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        available_only: bool = False,
        available_from: datetime.date | None = None,
        available_to: datetime.date | None = None,
        search: str | None = None,
    ) -> list[Car]:
        statement = select(Car)
        if available_only:
            statement = statement.where(Car.is_available.is_(True))
        if search:
            term = f"%{search.strip()}%"
            statement = statement.where(
                Car.brand.ilike(term) | Car.model.ilike(term) | Car.category.ilike(term)
            )
        if available_from and available_to:
            from app.models.reservation import Reservation

            booked = select(Reservation.id).where(
                Reservation.car_id == Car.id,
                Reservation.status != "cancelled",
                Reservation.start_date <= available_to,
                Reservation.end_date >= available_from,
            )
            statement = statement.where(~exists(booked))
        statement = statement.order_by(Car.id).offset(skip).limit(limit)
        return list((await db.scalars(statement)).all())

    async def get_by_id(self, db: AsyncSession, car_id: int) -> Car | None:
        return await db.get(Car, car_id)

    async def get_by_plate(self, db: AsyncSession, plate_number: str) -> Car | None:
        return await db.scalar(select(Car).where(Car.plate_number == plate_number))

    async def create(self, db: AsyncSession, data: CarCreate) -> Car:
        car = Car(**data.model_dump())
        db.add(car)
        await db.commit()
        await db.refresh(car)
        return car

    async def update(self, db: AsyncSession, car: Car, data: CarUpdate) -> Car:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(car, field, value)
        await db.commit()
        await db.refresh(car)
        return car

    async def delete(self, db: AsyncSession, car: Car) -> None:
        await db.delete(car)
        await db.commit()
