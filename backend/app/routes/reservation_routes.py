# APIRouter groups related endpoints; Depends injects the database session;
# Query describes query-string parameters; status gives readable status codes.
from fastapi import APIRouter, Depends, Query, status
# Session is only used for the type hints of the "db" parameter.
from sqlalchemy.orm import Session

# get_db is the dependency that opens and closes a session per request.
from app.database.connection import get_db
# The schemas define what goes in and what comes out.
from app.schemas.reservation import (
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)
# The service contains the actual rules.
from app.service.reservation_service import reservation_service

# prefix="/reservations" means every path below starts with /reservations.
# tags=["Reservations"] groups them together in the /docs page.
router = APIRouter(prefix="/reservations", tags=["Reservations"])


# CREATE: POST /reservations
@router.post(
    "",
    response_model=ReservationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Book a car for a customer",
)
def create_reservation(
    # payload is the JSON body, already validated by ReservationCreate.
    # It carries the car id, the customer id, the two dates and the price.
    payload: ReservationCreate,
    # Depends(get_db) opens a session before the function runs and closes it
    # after the response, then passes it in as "db".
    db: Session = Depends(get_db),
) -> ReservationRead:
    # The service checks the car, the customer, the dates and double-booking.
    return reservation_service.create_reservation(db, payload)


# READ (many): GET /reservations
@router.get(
    "", response_model=list[ReservationRead], summary="List reservations"
)
def list_reservations(
    # Query(0, ge=0) = optional ?skip=..., default 0, must be 0 or more.
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    # limit caps the page size so a huge response is impossible.
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    # The database session injected by FastAPI.
    db: Session = Depends(get_db),
) -> list[ReservationRead]:
    # Return the page of reservations, each with its car and customer inside.
    return reservation_service.list_reservations(db, skip, limit)


# READ (one): GET /reservations/{reservation_id}
@router.get(
    "/{reservation_id}",
    response_model=ReservationRead,
    summary="Get one reservation",
)
def get_reservation(
    # Read from the URL and converted to int; a non-number gives a 422.
    reservation_id: int,
    db: Session = Depends(get_db),
) -> ReservationRead:
    # The service raises 404 when the id does not exist.
    return reservation_service.get_reservation(db, reservation_id)


# UPDATE: PUT /reservations/{reservation_id}
@router.put(
    "/{reservation_id}",
    response_model=ReservationRead,
    summary="Update a reservation",
)
def update_reservation(
    # Which reservation to change.
    reservation_id: int,
    # Only the fields to change; the rest stay as they are.
    payload: ReservationUpdate,
    # Fresh database session for this request.
    db: Session = Depends(get_db),
) -> ReservationRead:
    # The service re-checks every rule using the old and new values together.
    return reservation_service.update_reservation(db, reservation_id, payload)


# DELETE: DELETE /reservations/{reservation_id}
# 204 No Content means "done, and there is no body to return".
@router.delete(
    "/{reservation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel a reservation",
)
def delete_reservation(
    reservation_id: int, db: Session = Depends(get_db)
) -> None:
    # Permanently delete the row; a missing id raises 404.
    reservation_service.delete_reservation(db, reservation_id)
