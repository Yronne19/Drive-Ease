# datetime gives us the "date" type (a day) and the "datetime" type (day+time).
import datetime

# Date stores a calendar day without a time part.
# ForeignKey makes a column point at the primary key of another table.
from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, func
# relationship() lets us read reservation.car and reservation.customer directly.
from sqlalchemy.orm import Mapped, mapped_column, relationship

# The two tables a reservation points at.
from app.models.car import Car
from app.models.user import User
# Every model must inherit from Base.
from app.database.base import Base
from app.utils.money import MoneyType


# A reservation is ONE booking: a CUSTOMER rents a CAR from start_date to
# end_date and pays total_price for it.
class Reservation(Base):
    # The real table name inside the database file.
    __tablename__ = "reservations"

    # Primary key of the reservation.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Which car is rented. ForeignKey("cars.id") means this value must be the
    # id of a row in the cars table. index=True keeps lookups by car fast.
    car_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cars.id"), nullable=False, index=True
    )

    # Which customer rents it. It points at users.id, so the column is named
    # customer_id to read nicely in the API ("who is the customer?").
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    # First day of the rental, for example 2026-12-10. A date has no time part.
    # How many units of the car this booking rents (for cars with many units).
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    start_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)

    # Last day of the rental. The service refuses an end before the start.
    end_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)

    # Money for the whole rental, for example 12500.00 for five days.
    # Numeric(12, 2) keeps the amount exact instead of a binary float.
    total_price: Mapped[int] = mapped_column(MoneyType(12, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(20), default="unpaid", nullable=False)
    amount_paid: Mapped[int] = mapped_column(MoneyType(12, 2), default=0, nullable=False)
    late_fee: Mapped[int] = mapped_column(MoneyType(12, 2), default=0, nullable=False)
    fuel_fee: Mapped[int] = mapped_column(MoneyType(12, 2), default=0, nullable=False)
    damage_fee: Mapped[int] = mapped_column(MoneyType(12, 2), default=0, nullable=False)
    late_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    pickup_time: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dropoff_time: Mapped[str | None] = mapped_column(String(20), nullable=True)
    addons: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    internal_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    driver_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    driver_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    driver_license_no: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fuel_out: Mapped[str | None] = mapped_column(String(20), nullable=True)
    fuel_in: Mapped[str | None] = mapped_column(String(20), nullable=True)
    checked_out_at: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    returned_at: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="confirmed", nullable=False)
    reference: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)

    # When the booking was created; the database fills in the time.
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # car and customer are NOT columns. They are Python shortcuts that
    # SQLAlchemy fills in from the two ids above, so reservation.car.brand and
    # reservation.customer.full_name work.
    # lazy="selectin" loads them in the same round trip as the reservation, so
    # the API response can still use them after the database session closes.
    car: Mapped[Car] = relationship(lazy="selectin")
    customer: Mapped[User] = relationship(lazy="selectin")

    @property
    def grand_total(self) -> int:
        """Rental price plus late, fuel and other additional fees."""
        return (
            int(self.total_price or 0)
            + int(self.late_fee or 0)
            + int(self.fuel_fee or 0)
            + int(self.damage_fee or 0)
        )

    # Nicer debug printing, e.g. <Reservation id=1 car=2 customer=3 ...>.
    def __repr__(self) -> str:
        # f-string built from the cheap columns only.
        return (
            f"<Reservation id={self.id} car={self.car_id} "
            f"customer={self.customer_id} "
            f"{self.start_date}->{self.end_date}>"
        )
