# HTTPException lets us stop a request and send a proper error status.
# "status" holds readable names such as 404_NOT_FOUND.
import datetime

from fastapi import HTTPException, status
# Session is the database conversation type for the hints below.
from sqlalchemy import select
from sqlalchemy.orm import Session

# The model, repository and schemas this service works with.
from app.models.car import Car
from app.models.maintenance import MaintenanceRecord
from app.models.reservation import Reservation
from app.repositories.car_repositories import CarRepository
from app.schemas.car import CarCreate, CarUpdate

# One repository object is enough for the whole application.
car_repository = CarRepository()


# The service layer holds the BUSINESS RULES:
# "a plate number must be unique", "return 404 when the car is missing", ...
# The route stays short because all of that lives here.
class CarService:
    # Simple pass-through: no rule to check when listing cars.
    def list_cars(
        self,
        db: Session,
        skip: int,
        limit: int,
        available_only: bool,
        available_from: datetime.date | None = None,
        available_to: datetime.date | None = None,
        search: str | None = None,
    ) -> list[Car]:
        # Ask the repository for the rows.
        return car_repository.get_all(
            db, skip, limit, available_only, available_from, available_to, search
        )

    # Find one car and fail with 404 when it does not exist.
    def get_car(self, db: Session, car_id: int) -> Car:
        # Ask the repository for the row.
        car = car_repository.get_by_id(db, car_id)
        # If nothing was found, stop the request with a 404 error.
        if car is None:
            # detail is the message the client sees in the JSON response.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Car with id {car_id} was not found",
            )
        # Otherwise hand the car back.
        return car

    # Create a car, but refuse a plate number that is already used.
    def create_car(self, db: Session, data: CarCreate) -> Car:
        data.plate_number = data.plate_number.strip().upper()
        data.brand = data.brand.strip()
        data.model = data.model.strip()
        # Look for a car with the same plate.
        existing = car_repository.get_by_plate(db, data.plate_number)
        # A plate number identifies a real vehicle, so duplicates are an error.
        if existing is not None:
            # 409 Conflict = "the request is valid but clashes with current data".
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Plate number {data.plate_number} is already registered",
            )
        if not data.is_available and data.status == "available":
            data.status = "unavailable"
        # No clash, so let the repository insert the row.
        return car_repository.create(db, data)

    # Update a car, checking the new plate number when it changes.
    def update_car(self, db: Session, car_id: int, data: CarUpdate) -> Car:
        # Reuse get_car so a missing id gives a 404 before anything else.
        car = self.get_car(db, car_id)
        if data.plate_number is not None:
            data.plate_number = data.plate_number.strip().upper()
        if data.brand is not None:
            data.brand = data.brand.strip()
        if data.model is not None:
            data.model = data.model.strip()
        # Only re-check uniqueness if the client sends a DIFFERENT plate.
        if (
            data.plate_number is not None
            and data.plate_number != car.plate_number
        ):
            # Is the new plate already taken by another car?
            other = car_repository.get_by_plate(db, data.plate_number)
            # If yes, reject the update with the same 409 error.
            if other is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Plate number {data.plate_number} "
                        "belongs to another car"
                    ),
                )
        # Keep is_available and status in sync when the client only toggles availability.
        if data.is_available is not None and data.status is None:
            if data.is_available:
                active_maintenance = db.scalar(
                    select(MaintenanceRecord.id).where(
                        MaintenanceRecord.car_id == car.id,
                        MaintenanceRecord.status != "completed",
                    ).limit(1)
                )
                if active_maintenance is not None:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Complete the open maintenance record before making this vehicle available",
                    )
                on_rent = db.scalar(
                    select(Reservation.id).where(
                        Reservation.car_id == car.id,
                        Reservation.status == "on_rent",
                    ).limit(1)
                )
                if on_rent is not None:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Vehicle is currently on rent",
                    )
                data.status = "available"
            elif car.status in {"available", "unavailable"}:
                data.status = "unavailable"
        # All rules passed, so apply the changes.
        return car_repository.update(db, car, data)

    # Delete a car after making sure it exists and has no linked records.
    def delete_car(self, db: Session, car_id: int) -> None:
        # get_car raises 404 for an unknown id, so a wrong id is not silent.
        car = self.get_car(db, car_id)
        has_reservations = db.scalar(
            select(Reservation.id).where(Reservation.car_id == car_id).limit(1)
        )
        if has_reservations is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a vehicle with existing reservations. Mark it unavailable instead.",
            )
        has_maintenance = db.scalar(
            select(MaintenanceRecord.id).where(MaintenanceRecord.car_id == car_id).limit(1)
        )
        if has_maintenance is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a vehicle with maintenance history. Mark it unavailable instead.",
            )
        # Remove the row.
        car_repository.delete(db, car)


# One service object that the routes import and call.
car_service = CarService()
