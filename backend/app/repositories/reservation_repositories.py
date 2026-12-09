# date is the type of the two dates we compare in has_overlap.
import datetime

# select() builds the SQL SELECT statement in Python style.
from sqlalchemy import select
# Session is the type of the database conversation we receive from FastAPI.
from sqlalchemy.orm import Session

# The table class we work with.
from app.models.reservation import Reservation
# The schemas coming from the client.
from app.schemas.reservation import ReservationCreate, ReservationUpdate


# The repository layer ONLY talks to the database.
# It has no idea about HTTP status codes or business rules; the service does.
class ReservationRepository:
    # Read many reservations, with paging.
    def get_all(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[Reservation]:
        # Start with "SELECT * FROM reservations", skipping and limiting rows.
        statement = select(Reservation).offset(skip).limit(limit)
        # scalars() unwraps rows into Reservation objects.
        return list(db.scalars(statement).all())

    # Read one reservation by its primary key, or None when it does not exist.
    def get_by_id(self, db: Session, reservation_id: int) -> Reservation | None:
        # db.get() is the fastest way to fetch a row by primary key.
        return db.get(Reservation, reservation_id)

    # Does this car already have a booking that touches the same days?
    # ignore_id lets an update skip the reservation being updated itself.
    def has_overlap(
        self,
        db: Session,
        car_id: int,
        start_date: datetime.date,
        end_date: datetime.date,
        ignore_id: int | None = None,
    ) -> bool:
        # Two date ranges overlap when each one starts before the other ends.
        statement = select(Reservation).where(
            # Same car only...
            Reservation.car_id == car_id,
            # ...and the old booking starts on or before the new end date...
            Reservation.start_date <= end_date,
            # ...and the old booking ends on or after the new start date.
            Reservation.end_date >= start_date,
        )
        # When updating, do not count the reservation we are editing.
        if ignore_id is not None:
            statement = statement.where(Reservation.id != ignore_id)
        # scalar() returns the first matching row, or None when there is none.
        return db.scalar(statement) is not None

    # Insert a new reservation row.
    def create(self, db: Session, data: ReservationCreate) -> Reservation:
        # model_dump() turns the schema into a dictionary that ** unpacks into
        # keyword arguments for the Reservation class.
        reservation = Reservation(**data.model_dump())
        # add() puts the object in the session (not saved yet).
        db.add(reservation)
        # commit() writes the INSERT to the database.
        db.commit()
        # refresh() reloads the row to get the generated id and created_at.
        db.refresh(reservation)
        # Hand the saved object back to the service.
        return reservation

    # Apply a partial update to an existing reservation.
    def update(
        self, db: Session, reservation: Reservation, data: ReservationUpdate
    ) -> Reservation:
        # exclude_unset=True keeps only the fields the client actually sent.
        # exclude_none=True drops explicit nulls: a reservation has no field
        # that may be emptied, every column is required.
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        # Loop over every field that changed and set it on the object.
        for field, value in changes.items():
            # setattr(reservation, "total_price", 9000) is the same as a = b.
            setattr(reservation, field, value)
        # Save the changes with an UPDATE statement.
        db.commit()
        # Reload so the returned object matches the database exactly.
        db.refresh(reservation)
        # Return the updated reservation.
        return reservation

    # Delete an existing reservation.
    def delete(self, db: Session, reservation: Reservation) -> None:
        # Mark the object for deletion.
        db.delete(reservation)
        # Actually run the DELETE statement.
        db.commit()
