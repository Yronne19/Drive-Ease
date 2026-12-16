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
from app.utils.categories import compute_categories, derived_categories

log = get_logger("cars")
car_repository = CarRepository()


class CarService:
    @staticmethod
    def _clean_plates(plates: list[str] | None) -> list[str]:
        cleaned: list[str] = []
        for plate in plates or []:
            text = str(plate or "").strip().upper()
            if text and text not in cleaned:
                cleaned.append(text)
        return cleaned

    async def _check_plates_free(
        self, db: AsyncSession, plates: list[str], exclude_id: int | None = None
    ) -> None:
        taken = await car_repository.plates_in_use(db, plates, exclude_id=exclude_id)
        if taken:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Plate number {taken[0]} is already registered",
            )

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
        primary = data.plate_number.strip().upper()
        plates = self._clean_plates(data.plate_numbers)
        if primary and not plates:
            plates = [primary]
        elif primary and plates and plates[0] != primary:
            if primary not in plates:
                plates.insert(0, primary)
        quantity = max(1, int(data.quantity or 1))
        if len(plates) != quantity:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Enter one unique plate number for each of the {quantity} "
                    f"unit(s). {len(plates)} plate number(s) given."
                ),
            )
        data.plate_numbers = plates
        data.plate_number = plates[0]
        data.brand = data.brand.strip()
        data.model = data.model.strip()
        await self._check_plates_free(db, plates)
        if not data.is_available and data.status == "available":
            data.status = "unavailable"
        data.categories = compute_categories(
            data.category, data.price_per_day, data.brand, data.model, data.categories
        )
        car = await car_repository.create(db, data)
        log.info("Car created id=%s %s %s plate=%s", car.id, car.brand, car.model, car.plate_number)
        return car

    async def update_car(self, db: AsyncSession, car_id: int, data: CarUpdate) -> Car:
        car = await self.get_car(db, car_id)
        if data.plate_number is not None:
            data.plate_number = data.plate_number.strip().upper()
        if data.plate_numbers is not None:
            plates = self._clean_plates(data.plate_numbers)
            quantity = int(data.quantity if data.quantity is not None else (car.quantity or 1))
            if len(plates) != max(1, quantity):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        f"Enter one unique plate number for each of the {max(1, quantity)} "
                        f"unit(s). {len(plates)} plate number(s) given."
                    ),
                )
            data.plate_numbers = plates
            if data.plate_number is None:
                data.plate_number = plates[0]
        elif data.plate_number is not None and data.plate_number != car.plate_number:
            existing_plates = self._clean_plates(car.plate_numbers or [car.plate_number])
            existing_plates = [
                data.plate_number if plate == str(car.plate_number).upper() else plate
                for plate in existing_plates
            ] or [data.plate_number]
            if data.plate_number not in existing_plates:
                existing_plates[0] = data.plate_number
            existing_plates = [data.plate_number] + [
                p for p in existing_plates if p != data.plate_number
            ]
            data.plate_numbers = self._clean_plates(existing_plates)
        if data.brand is not None:
            data.brand = data.brand.strip()
        if data.model is not None:
            data.model = data.model.strip()
        # Recompute the category list from the new details. Keep manual extras.
        new_category = data.category if data.category is not None else car.category
        new_price = data.price_per_day if data.price_per_day is not None else car.price_per_day
        new_brand = data.brand if data.brand is not None else car.brand
        new_model = data.model if data.model is not None else car.model
        previous_auto = set(derived_categories(
            car.category, car.price_per_day, car.brand, car.model
        ))
        manual_extras = [
            item for item in (car.categories or []) if item not in previous_auto
        ]
        if data.categories is not None:
            manual_extras = [
                item for item in data.categories
                if item.casefold() != str(new_category).casefold()
            ]
        data.categories = compute_categories(
            new_category, new_price, new_brand, new_model, manual_extras
        )
        if data.plate_numbers is not None:
            await self._check_plates_free(db, data.plate_numbers, exclude_id=car.id)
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
