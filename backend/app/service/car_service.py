import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.car import Car
from app.models.maintenance import MaintenanceRecord
from app.models.reservation import Reservation
from app.repositories.car_repositories import CarRepository
from app.schemas.car import CarCreate, CarUpdate

log = get_logger("cars")
car_repository = CarRepository()


class CarService:
    async def list_cars(
        self,
        db: AsyncSession,
        skip: int,
        limit: int,
        available_only: bool,
        available_from: datetime.date | None = None,
        available_to: datetime.date | None = None,
        search: str | None = None,
    ) -> list[Car]:
        return await car_repository.get_all(
            db, skip, limit, available_only, available_from, available_to, search
        )

    async def get_car(self, db: AsyncSession, car_id: int) -> Car:
        car = await car_repository.get_by_id(db, car_id)
        if car is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Car with id {car_id} was not found",
            )
        return car

    async def create_car(self, db: AsyncSession, data: CarCreate) -> Car:
        data.plate_number = data.plate_number.strip().upper()
        data.brand = data.brand.strip()
        data.model = data.model.strip()
        existing = await car_repository.get_by_plate(db, data.plate_number)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Plate number {data.plate_number} is already registered",
            )
        if not data.is_available and data.status == "available":
            data.status = "unavailable"
        car = await car_repository.create(db, data)
        log.info("Car created id=%s %s %s plate=%s", car.id, car.brand, car.model, car.plate_number)
        return car

    async def update_car(self, db: AsyncSession, car_id: int, data: CarUpdate) -> Car:
        car = await self.get_car(db, car_id)
        if data.plate_number is not None:
            data.plate_number = data.plate_number.strip().upper()
        if data.brand is not None:
            data.brand = data.brand.strip()
        if data.model is not None:
            data.model = data.model.strip()
        if data.plate_number is not None and data.plate_number != car.plate_number:
            other = await car_repository.get_by_plate(db, data.plate_number)
            if other is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Plate number {data.plate_number} belongs to another car",
                )
        if data.is_available is not None and data.status is None:
            if data.is_available:
                active_maintenance = await db.scalar(
                    select(MaintenanceRecord.id)
                    .where(
                        MaintenanceRecord.car_id == car.id,
                        MaintenanceRecord.status != "completed",
                    )
                    .limit(1)
                )
                if active_maintenance is not None:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Complete the open maintenance record before making this vehicle available",
                    )
                on_rent = await db.scalar(
                    select(Reservation.id)
                    .where(
                        Reservation.car_id == car.id,
                        Reservation.status == "on_rent",
                    )
                    .limit(1)
                )
                if on_rent is not None:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Vehicle is currently on rent",
                    )
                data.status = "available"
            elif car.status in {"available", "unavailable"}:
                data.status = "unavailable"
        updated = await car_repository.update(db, car, data)
        log.info("Car updated id=%s", car_id)
        return updated

    async def delete_car(self, db: AsyncSession, car_id: int) -> None:
        car = await self.get_car(db, car_id)
        has_reservations = await db.scalar(
            select(Reservation.id).where(Reservation.car_id == car_id).limit(1)
        )
        if has_reservations is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a vehicle with existing reservations. Mark it unavailable instead.",
            )
        has_maintenance = await db.scalar(
            select(MaintenanceRecord.id).where(MaintenanceRecord.car_id == car_id).limit(1)
        )
        if has_maintenance is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a vehicle with maintenance history. Mark it unavailable instead.",
            )
        await car_repository.delete(db, car)
        log.info("Car deleted id=%s", car_id)


car_service = CarService()
