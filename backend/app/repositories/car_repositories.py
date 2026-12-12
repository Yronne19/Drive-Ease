# select() builds the SQL SELECT statement in Python style.
import datetime

from sqlalchemy import exists, select
# Session is the type of the database conversation we receive from FastAPI.
from sqlalchemy.orm import Session

# The table class we work with.
from app.models.car import Car
# The schemas coming from the client.
from app.schemas.car import CarCreate, CarUpdate


# The repository layer ONLY talks to the database.
# It has no idea about HTTP status codes or business rules; the service does.
class CarRepository:
    # Read many cars, with paging and an optional filter.
    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        available_only: bool = False,
        available_from: datetime.date | None = None,
        available_to: datetime.date | None = None,
        search: str | None = None,
    ) -> list[Car]:
        # Start with "SELECT * FROM cars".
        statement = select(Car)
        # If the caller only wants free cars, add a WHERE condition.
        if available_only:
            # .is_(True) writes "is_available IS 1" in SQL.
            statement = statement.where(Car.is_available.is_(True))
        if search:
            term = f"%{search.strip()}%"
            statement = statement.where(
                Car.brand.ilike(term)
                | Car.model.ilike(term)
                | Car.category.ilike(term)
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
        # offset/limit implement paging: skip the first N, return at most M.
        statement = statement.offset(skip).limit(limit)
        # scalars() unwraps the rows into Car objects; list() makes a plain list.
        return list(db.scalars(statement).all())

    # Read one car by its primary key, or None when it does not exist.
    def get_by_id(self, db: Session, car_id: int) -> Car | None:
        # db.get() is the fastest way to fetch a row by primary key.
        return db.get(Car, car_id)

    # Read one car by plate number. Used to block duplicate plates.
    def get_by_plate(self, db: Session, plate_number: str) -> Car | None:
        # scalar() returns a single Car or None instead of a list.
        return db.scalar(
            select(Car).where(Car.plate_number == plate_number)
        )

    # Insert a new car row.
    def create(self, db: Session, data: CarCreate) -> Car:
        # model_dump() turns the Pydantic schema into a plain dictionary,
        # and ** unpacks it into keyword arguments for the Car class.
        car = Car(**data.model_dump())
        # add() puts the object in the session (not saved yet).
        db.add(car)
        # commit() writes the INSERT to the database.
        db.commit()
        # refresh() reloads the row so we get the database-generated id
        # and created_at values back.
        db.refresh(car)
        # Give the saved object back to the service.
        return car

    # Apply a partial update to an existing car.
    def update(self, db: Session, car: Car, data: CarUpdate) -> Car:
        # exclude_unset=True keeps only the fields the client actually sent,
        # so a missing field does not overwrite the old value with None.
        changes = data.model_dump(exclude_unset=True)
        # Loop over every field that changed and set it on the object.
        for field, value in changes.items():
            # setattr(car, "brand", "Honda") is the same as car.brand = "Honda".
            setattr(car, field, value)
        # Save the changes with an UPDATE statement.
        db.commit()
        # Reload so the returned object matches the database exactly.
        db.refresh(car)
        # Return the updated car.
        return car

    # Delete an existing car.
    def delete(self, db: Session, car: Car) -> None:
        # Mark the object for deletion.
        db.delete(car)
        # Actually run the DELETE statement.
        db.commit()
