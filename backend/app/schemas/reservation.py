# date is the type of the two rental dates, datetime the type of created_at.
import datetime

# BaseModel is the parent of every schema; ConfigDict and Field add rules.
from pydantic import BaseModel, ConfigDict, Field

# The nested schemas: a reservation response shows its car and its customer.
from app.schemas.car import CarRead
from app.schemas.user import UserRead


# ReservationBase holds the fields shared by input and output.
class ReservationBase(BaseModel):
    # Which car is rented: the id of an existing car.
    # gt=0 means the id must be a positive number.
    car_id: int = Field(..., gt=0, examples=[1])
    # Which customer rents it: the id of an existing user.
    customer_id: int = Field(..., gt=0, examples=[1])
    # First rental day. FastAPI converts "2026-12-10" into a Python date.
    start_date: datetime.date = Field(..., examples=["2026-12-10"])
    # Last rental day.
    end_date: datetime.date = Field(..., examples=["2026-12-15"])
    # Price for the whole rental; 0 or a negative price is rejected.
    total_price: float = Field(..., gt=0, examples=[12500.0])


# ReservationCreate is the body of POST /reservations.
class ReservationCreate(ReservationBase):
    # No extra fields, so the body stays empty.
    pass


# ReservationUpdate is the body of PUT /reservations/{id}.
# Every field is optional, so the client can send only what changed.
class ReservationUpdate(BaseModel):
    # New car, optional.
    car_id: int | None = Field(default=None, gt=0)
    # New customer, optional.
    customer_id: int | None = Field(default=None, gt=0)
    # New start day, optional.
    start_date: datetime.date | None = None
    # New end day, optional.
    end_date: datetime.date | None = None
    # New total price, optional, still must be greater than 0 when sent.
    total_price: float | None = Field(default=None, gt=0)


# ReservationRead is what the API sends BACK. It includes the full car and
# customer objects, so the client sees the brand, plate, name and email
# without making a second request.
class ReservationRead(ReservationBase):
    # The database id of the reservation.
    id: int
    # The rented car, built from the CarRead schema.
    car: CarRead
    # The customer who rented it, built from the UserRead schema.
    customer: UserRead
    # When the booking was created.
    created_at: datetime.datetime | None = None
    # from_attributes=True lets Pydantic read the SQLAlchemy attributes,
    # including the reservation.car and reservation.customer relationships.
    model_config = ConfigDict(from_attributes=True)
