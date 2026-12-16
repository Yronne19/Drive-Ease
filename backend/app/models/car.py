# datetime is used for the "created_at" column type.
import datetime
# The column types we need, plus func for the database-side "now()" default.
from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, func
# Mapped / mapped_column give us typed columns (SQLAlchemy 2.0 style).
from sqlalchemy.orm import Mapped, mapped_column

# Every model must inherit from Base, else SQLAlchemy will not create its table.
from app.database.base import Base
from app.utils.money import MoneyType


# This Python class represents the "cars" table of the database.
class Car(Base):
    # The real table name inside the database file.
    __tablename__ = "cars"

    # Primary key: a unique number the database gives to every row.
    # index=True makes lookups by id fast.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Car brand, for example "Toyota". It cannot be NULL (empty) in the database.
    brand: Mapped[str] = mapped_column(String(50), nullable=False)

    # Car model, for example "Vios". Maximum 50 characters.
    model: Mapped[str] = mapped_column(String(50), nullable=False)

    # Year the car was made, for example 2022.
    year: Mapped[int] = mapped_column(Integer, nullable=False)

    # Plate number. unique=True makes the database itself reject duplicates.
    # index=True makes searching by plate fast (the service searches on create).
    plate_number: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )

    # Rental price for one day. Numeric(10, 2) = exact decimal money,
    # up to 99,999,999.99 with exactly two decimal places.
    price_per_day: Mapped[int] = mapped_column(MoneyType(10, 2), nullable=False)

    category: Mapped[str] = mapped_column(String(30), default="Sedan", nullable=False)
    # Every category this car belongs to, for example ["Hatchback", "Economy"].
    categories: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    # How many units of this car model are in the fleet.
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # One plate number for each unit of this model. The first matches
    # plate_number, which stays as the main (primary) plate.
    plate_numbers: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    transmission: Mapped[str] = mapped_column(String(30), default="Automatic", nullable=False)
    seats: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Real-world fleet details used by the ERD and future reports.
    color: Mapped[str | None] = mapped_column(String(30), nullable=True)
    fuel_type: Mapped[str] = mapped_column(String(20), default="Gasoline", nullable=False)
    odometer: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Whether the car can be rented right now. New rows default to True.
    is_available: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    # Explicit fleet status: available, rented, maintenance, or unavailable.
    # This keeps "on rent" and "in maintenance" separate on every screen.
    status: Mapped[str] = mapped_column(
        String(20), default="available", nullable=False
    )

    # When the row was created. server_default=func.now() lets the DATABASE
    # fill in the current time, so Python never has to send it.
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # __repr__ is not required by the database; it only makes debug printing
    # nicer, e.g. <Car id=1 Toyota Vios plate=ABC-1234>.
    def __repr__(self) -> str:
        # f-string that shows the most useful fields.
        return (
            f"<Car id={self.id} {self.brand} {self.model} "
            f"plate={self.plate_number}>"
        )
