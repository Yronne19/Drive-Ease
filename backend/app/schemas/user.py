# datetime lets the response include the created_at timestamp.
import datetime

# BaseModel is the parent of every schema; ConfigDict and Field add rules.
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# UserBase holds the fields that are the same for input and output.
# Pydantic validates incoming JSON against these types before our code runs.
class UserBase(BaseModel):
    # "..." means the field is required. min/max_length protect the database.
    full_name: str = Field(
        ..., min_length=2, max_length=100, examples=["Maria Santos"]
    )
    # Email is required. min_length=5 rejects obviously wrong values like "a@b".
    email: str = Field(
        ..., min_length=5, max_length=120, examples=["maria@example.com"]
    )
    # Phone is optional: the client may leave it out or send null.
    phone: str | None = Field(
        default=None, max_length=30, examples=["09171234567"]
    )
    license_number: str | None = Field(default=None, max_length=50)


# UserCreate is the body of POST /users and /auth/register.
class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class AdminUserCreate(UserCreate):
    role: str = Field(default="customer", pattern="^(customer|staff|admin)$")


# UserUpdate is the body of PUT /users/{id}.
# Every field is optional so the client can send only what changed.
class UserUpdate(BaseModel):
    # "| None" plus default=None means: this field may be missing or null.
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    # Email, optional.
    email: str | None = Field(default=None, min_length=5, max_length=120)
    # Phone, optional.
    phone: str | None = Field(default=None, max_length=30)
    license_number: str | None = Field(default=None, max_length=50)
    role: str | None = Field(default=None, pattern="^(customer|staff|admin)$")
    is_active: bool | None = None
    preferences: dict[str, Any] | None = None


# UserRead is what the API sends BACK to the client.
# It inherits the customer fields and adds what only the database knows.
class UserRead(UserBase):
    # The database id, needed by the reservation endpoints.
    id: int
    # When the row was created; it may be None right after an insert.
    created_at: datetime.datetime | None = None
    role: str
    is_active: bool
    preferences: dict[str, Any] | None = None
    profile_picture_url: str | None = None
    # from_attributes=True lets Pydantic read attributes of a SQLAlchemy object
    # (user.full_name, user.id, ...) instead of only dictionaries.
    model_config = ConfigDict(from_attributes=True)


class PasswordResetRequest(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfilePictureUpload(BaseModel):
    filename: str = Field(..., min_length=3, max_length=200)
    data_base64: str = Field(..., min_length=8, max_length=7_000_000)
