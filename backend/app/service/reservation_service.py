# date is the type of the two dates the rules below compare.
import datetime

# HTTPException lets us stop a request and send a proper error status.
# "status" holds readable names such as 404_NOT_FOUND.
from fastapi import HTTPException, status
# Session is the database conversation type for the hints below.
from sqlalchemy.orm import Session

# The model and the schemas this service works with.
from app.models.reservation import Reservation
from app.repositories.reservation_repositories import ReservationRepository
from app.schemas.reservation import ReservationCreate, ReservationUpdate
# A reservation needs a real car and a real customer, so we reuse the other
# two repositories to look them up.
from app.repositories.car_repositories import CarRepository
from app.repositories.user_repositories import UserRepository

# One object of each repository is enough for the whole application.
reservation_repository = ReservationRepository()
car_repository = CarRepository()
user_repository = UserRepository()


# The service layer holds the BUSINESS RULES of a booking:
# "the car must exist", "the end day cannot be before the start day",
# "the same car cannot be booked twice for the same days".
class ReservationService:
    # Small helper: return the car or stop with 404.
    def _require_car(self, db: Session, car_id: int):
        # Ask the repository for the car.
        car = car_repository.get_by_id(db, car_id)
        # A reservation cannot point at a car that does not exist.
        if car is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Car with id {car_id} was not found",
            )
        # Hand the car back so the caller can use its price if needed.
        return car

    # Small helper: return the customer or stop with 404.
    def _require_customer(self, db: Session, customer_id: int):
        # Ask the repository for the user row.
        customer = user_repository.get_by_id(db, customer_id)
        # Same rule: the customer must exist.
        if customer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {customer_id} was not found",
            )
        # Hand the customer back.
        return customer

    # Small helper: the two dates must make sense.
    # 422 is the status FastAPI itself uses for invalid input.
    def _check_dates(
        self, start_date: datetime.date | None, end_date: datetime.date | None
    ) -> None:
        # A partial update could leave one of them missing; refuse that.
        if start_date is None or end_date is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Both start_date and end_date are required",
            )
        # You cannot return a car before you take it.
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_date must be the same day as start_date or later",
            )

    # Small helper: the car must be free for those days.
    def _check_overlap(
        self,
        db: Session,
        car_id: int,
        start_date: datetime.date,
        end_date: datetime.date,
        ignore_id: int | None = None,
    ) -> None:
        # Ask the repository whether another booking already covers these days.
        clash = reservation_repository.has_overlap(
            db, car_id, start_date, end_date, ignore_id
        )
        # One car cannot be in two places at once.
        if clash:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Car {car_id} is already booked between "
                    f"{start_date} and {end_date}"
                ),
            )

    # List reservations; no rule to check here.
    def list_reservations(
        self, db: Session, skip: int, limit: int
    ) -> list[Reservation]:
        # Ask the repository for the rows.
        return reservation_repository.get_all(db, skip, limit)

    # Find one reservation and fail with 404 when it does not exist.
    def get_reservation(self, db: Session, reservation_id: int) -> Reservation:
        # Ask the repository for the row.
        reservation = reservation_repository.get_by_id(db, reservation_id)
        # If nothing was found, stop the request with a 404 error.
        if reservation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reservation with id {reservation_id} was not found",
            )
        # Otherwise hand the reservation back.
        return reservation

    # Create a booking after checking every rule.
    def create_reservation(
        self, db: Session, data: ReservationCreate
    ) -> Reservation:
        # 1) The car must exist.
        self._require_car(db, data.car_id)
        # 2) The customer must exist.
        self._require_customer(db, data.customer_id)
        # 3) The dates must make sense.
        self._check_dates(data.start_date, data.end_date)
        # 4) That car must be free for these days.
        self._check_overlap(db, data.car_id, data.start_date, data.end_date)
        # All rules passed, so let the repository insert the row.
        return reservation_repository.create(db, data)

    # Update a booking, re-checking the rules with the MERGED values.
    def update_reservation(
        self, db: Session, reservation_id: int, data: ReservationUpdate
    ) -> Reservation:
        # get_reservation raises 404 for an unknown id before anything else.
        reservation = self.get_reservation(db, reservation_id)
        # exclude_unset=True keeps only the fields the client actually sent.
        changes = data.model_dump(exclude_unset=True)
        # Work out the final values: the new one if sent, else the old one.
        car_id = changes.get("car_id", reservation.car_id)
        customer_id = changes.get("customer_id", reservation.customer_id)
        start_date = changes.get("start_date", reservation.start_date)
        end_date = changes.get("end_date", reservation.end_date)
        # Re-run the same four rules on the values the row will end up with.
        self._require_car(db, car_id)
        self._require_customer(db, customer_id)
        self._check_dates(start_date, end_date)
        # ignore_id lets this reservation keep its own days.
        self._check_overlap(db, car_id, start_date, end_date, reservation.id)
        # Apply the changes through the repository.
        return reservation_repository.update(db, reservation, data)

    # Delete a booking after making sure it exists.
    def delete_reservation(self, db: Session, reservation_id: int) -> None:
        # get_reservation raises 404 for an unknown id, so it is never silent.
        reservation = self.get_reservation(db, reservation_id)
        # Remove the row.
        reservation_repository.delete(db, reservation)


# One service object that the routes import and call.
reservation_service = ReservationService()
