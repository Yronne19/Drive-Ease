# datetime lets the response include the created_at timestamp.
import datetime
from typing import Annotated

# BaseModel is the parent of every schema; Field adds validation rules.
from pydantic import BeforeValidator, BaseModel, ConfigDict, Field

from app.utils.money import to_int_money

Money = Annotated[int, BeforeValidator(to_int_money)]


# CarBase holds the fields that are the same for input and output.
# Pydantic validates incoming JSON against these types before our code runs.
class CarBase(BaseModel):
    # "..." means the field is required. min_length/max_length protect the DB.
    brand: str = Field(..., min_length=2, max_length=50, examples=["Toyota"])
    # Car model, required, 1 to 50 characters.
    model: str = Field(..., min_length=1, max_length=50, examples=["Vios"])
    # ge = greater or equal, le = less or equal. Keeps years realistic.
    year: int = Field(..., ge=1990, le=2100, examples=[2022])
    # Plate number, required, at least 3 characters.
    plate_number: str = Field(
        ..., min_length=3, max_length=20, examples=["ABC-1234"]
    )
    # One plate number per unit of this model. The first one is plate_number.
    plate_numbers: list[str] = Field(default_factory=list)
    # gt = greater than. A price of 0 or a negative price is rejected.
    price_per_day: Money = Field(..., gt=0, examples=[2200])
    category: str = Field(default="Sedan", min_length=2, max_length=30)
    # Extra categories chosen by the admin. Automatic rules add more.
    categories: list[str] = Field(default_factory=list)
    quantity: int = Field(default=1, ge=1)
    transmission: str = Field(default="Automatic", min_length=2, max_length=30)
    seats: int = Field(default=5, ge=1, le=20)
    rating: float = Field(default=0, ge=0, le=5)
    image_url: str | None = Field(default=None, max_length=500)
    color: str | None = Field(default=None, max_length=30)
    fuel_type: str = Field(default="Gasoline", min_length=2, max_length=20)
    odometer: int = Field(default=0, ge=0)
    status: str = Field(default="available", pattern="^(available|rented|maintenance|unavailable)$")
    # Optional on input: if the client does not send it, it stays True.
    is_available: bool = True


# CarCreate is the body of POST /cars. It adds nothing, but having its own
# class means later changes to CarBase do not need a second schema.
class CarCreate(CarBase):
    # No extra fields, so the body stays empty.
    pass


# CarUpdate is the body of PUT /cars/{id}.
# Every field is optional so the client can send only what changed.
class CarUpdate(BaseModel):
    # "| None" plus default=None means: this field may be missing or null.
    brand: str | None = Field(default=None, min_length=2, max_length=50)
    # Model of the car, optional.
    model: str | None = Field(default=None, min_length=1, max_length=50)
    # Year of the car, optional, same limits as before.
    year: int | None = Field(default=None, ge=1990, le=2100)
    # Plate number, optional.
    plate_number: str | None = Field(default=None, min_length=3, max_length=20)
    # One plate number per unit, optional.
    plate_numbers: list[str] | None = None
    # Price, optional, still must be greater than 0 when provided.
    price_per_day: Money | None = Field(default=None, gt=0)
    category: str | None = Field(default=None, min_length=2, max_length=30)
    categories: list[str] | None = None
    quantity: int | None = Field(default=None, ge=1)
    transmission: str | None = Field(default=None, min_length=2, max_length=30)
    seats: int | None = Field(default=None, ge=1, le=20)
    rating: float | None = Field(default=None, ge=0, le=5)
    image_url: str | None = Field(default=None, max_length=500)
    color: str | None = Field(default=None, max_length=30)
    fuel_type: str | None = Field(default=None, min_length=2, max_length=20)
    odometer: int | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(available|rented|maintenance|unavailable)$")
    # Availability flag, optional.
    is_available: bool | None = None


class CarImageView(BaseModel):
    label: str
    url: str


# CarRead is what the API sends BACK to the client.
# It inherits the car fields and adds the ones only the database knows.
class CarRead(CarBase):
    # The database id, needed to call GET/PUT/DELETE /cars/{id}.
    id: int
    # Units of this car that are currently booked or on rent.
    rented_units: int = 0
    # Units the customer can book now (quantity minus rented/blocked units).
    available_units: int = 0
    image_gallery: list[CarImageView] = Field(default_factory=list)
    # When the row was created. It comes from the database, so it may be None.
    created_at: datetime.datetime | None = None
    # from_attributes=True lets Pydantic read attributes of a SQLAlchemy object
    # (car.brand, car.id, ...) instead of only dictionaries.
    model_config = ConfigDict(from_attributes=True)


class CarImageUpload(BaseModel):
    filename: str = Field(..., min_length=3, max_length=200)
    data_base64: str = Field(..., min_length=8)
    category: str | None = Field(default=None, min_length=2, max_length=40)
