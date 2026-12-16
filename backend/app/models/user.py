# datetime is the type of the "created_at" column below.
import datetime

# The column types we need, plus func for the database-side "now()" default.
from sqlalchemy import DateTime, Integer, JSON, String, func
# Mapped / mapped_column give us typed columns (SQLAlchemy 2.0 style).
from sqlalchemy.orm import Mapped, mapped_column

# Every model must inherit from Base, else SQLAlchemy will not create its table.
from app.database.base import Base


# A "user" in this project is a CUSTOMER of Drive Ease: the person who rents
# a car. The class is called User, the word the business uses is "customer".
class User(Base):
    # The real table name inside the database file.
    __tablename__ = "users"

    # Primary key: the unique number the database gives to every row.
    # index=True makes lookups by id fast.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Full name, for example "Maria Santos". It cannot be NULL in the database.
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Username is optional for old rows, but unique when present.
    username: Mapped[str | None] = mapped_column(
        String(50), unique=True, index=True, nullable=True
    )

    # Email address. unique=True makes the database itself reject duplicates,
    # and index=True keeps the "find by email" search fast.
    email: Mapped[str] = mapped_column(
        String(120), unique=True, index=True, nullable=False
    )

    # Phone number is optional, so "str | None" allows the column to be empty.
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    license_number: Mapped[str | None] = mapped_column(String(50), nullable=True)

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[str] = mapped_column(String(20), default="customer", nullable=False)

    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    # active | inactive | suspended. Kept in sync with is_active.
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)

    preferences: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)
    profile_picture_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # When the row was created. server_default=func.now() lets the DATABASE
    # fill in the current time, so Python never has to send it.
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # __repr__ is not required by the database; it only makes debug printing
    # nicer, e.g. <User id=1 Maria Santos>.
    def __repr__(self) -> str:
        # f-string that shows the most useful fields.
        return f"<User id={self.id} {self.full_name}>"
