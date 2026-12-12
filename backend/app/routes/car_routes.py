import datetime

# APIRouter groups related endpoints; Depends injects the database session;
# Query describes query-string parameters; status gives readable status codes.
from fastapi import APIRouter, Depends, Query, status
# Session is only used for the type hints of the "db" parameter.
from sqlalchemy.orm import Session

# get_db is the dependency that opens and closes a session per request.
from app.database.connection import get_db
from app.dependencies import require_staff
from app.models.user import User
# The schemas define what goes in and what comes out.
from app.schemas.car import CarCreate, CarRead, CarUpdate
# The service contains the actual rules.
from app.service.car_service import car_service

# prefix="/cars" means every path below starts with /cars.
# tags=["Cars"] groups them together in the /docs page.
router = APIRouter(prefix="/cars", tags=["Cars"])


# CREATE: POST /cars
# response_model=CarRead means the returned Car is converted to a CarRead
# JSON object, so no extra database fields can leak out.
@router.post(
    "",
    response_model=CarRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new car to the fleet",
)
def create_car(
    # payload is the JSON body, already validated by CarCreate.
    payload: CarCreate,
    # Depends(get_db) opens a session before the function runs and closes it
    # after the response, then passes it in as "db".
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    # Hand the work to the service and return whatever it gives back.
    return car_service.create_car(db, payload)


# READ (many): GET /cars
@router.get("", response_model=list[CarRead], summary="List cars")
def list_cars(
    # Query(0, ge=0) = optional ?skip=..., default 0, must be 0 or more.
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    # limit caps the page size so nobody can request 1,000,000 rows at once.
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    # ?available_only=true returns only cars that are free to rent.
    available_only: bool = Query(default=False),
    available_from: datetime.date | None = Query(default=None),
    available_to: datetime.date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=80),
    # The database session injected by FastAPI.
    db: Session = Depends(get_db),
) -> list[CarRead]:
    # Return the page of cars.
    if (available_from is None) != (available_to is None):
        from fastapi import HTTPException

        raise HTTPException(422, "available_from and available_to must be provided together")
    if available_from and available_to and available_to < available_from:
        from fastapi import HTTPException

        raise HTTPException(422, "available_to must be on or after available_from")
    return car_service.list_cars(
        db, skip, limit, available_only, available_from, available_to, search
    )


# READ (one): GET /cars/{car_id}
# car_id is read from the URL and converted to int; a non-number gives a 422.
@router.get("/{car_id}", response_model=CarRead, summary="Get one car")
def get_car(car_id: int, db: Session = Depends(get_db)) -> CarRead:
    # The service raises 404 when the id does not exist.
    return car_service.get_car(db, car_id)


# UPDATE: PUT /cars/{car_id}
@router.put("/{car_id}", response_model=CarRead, summary="Update a car")
def update_car(
    # Which car to change.
    car_id: int,
    # Only the fields to change; the rest stay as they are.
    payload: CarUpdate,
    # Fresh database session for this request.
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    # The service merges the changes and checks plate uniqueness.
    return car_service.update_car(db, car_id, payload)


# DELETE: DELETE /cars/{car_id}
# 204 No Content means "done, and there is no body to return".
@router.delete(
    "/{car_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a car",
)
def delete_car(
    car_id: int,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> None:
    # Permanently delete the row; a missing id raises 404.
    car_service.delete_car(db, car_id)
import datetime

