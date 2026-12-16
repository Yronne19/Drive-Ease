# datetime lets the response include the created_at timestamp.
import datetime

# BaseModel is the parent of every schema; ConfigDict and Field add rules.
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,50}$")
_PHONE_PATTERN = re.compile(r"^(?:09\d{9}|\+639\d{9})$")


def _clean_email(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip().lower()
    if not text:
        return None
    if not _EMAIL_PATTERN.fullmatch(text):
        raise ValueError("Enter a valid email address")
    return text


def _clean_phone(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    compact = "".join(ch for ch in text if ch.isdigit() or ch == "+")
    if compact.startswith("63") and not compact.startswith("+"):
        compact = "+" + compact
    if compact.startswith("+63") and len(compact) == 12:
        compact = "0" + compact[3:]
    if not _PHONE_PATTERN.fullmatch(compact):
        raise ValueError("Enter a valid PH mobile number (09XXXXXXXXX or +639XXXXXXXXX)")
    return compact


def _clean_username(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip().lower()
    if not text:
        return None
    if not _USERNAME_PATTERN.fullmatch(text):
        raise ValueError("Username must be 3-50 letters, numbers, dots, dashes or underscores")
    return text


# UserBase holds the fields that are the same for input and output.
# Pydantic validates incoming JSON against these types before our code runs.
class UserBase(BaseModel):
    # "..." means the field is required. min/max_length protect the database.
    full_name: str = Field(
        ..., min_length=2, max_length=100, examples=["Maria Santos"]
    )
    username: str | None = Field(
        default=None, max_length=50, examples=["maria.santos"]
    )
    # Email is required. min_length=5 rejects obviously wrong values like "a@b".
    email: str = Field(
        ..., min_length=5, max_length=120, examples=["maria@example.com"]
    )
    # Phone is optional: the client may leave it out or send null.
    phone: str | None = Field(
        default=None, max_length=30, examples=["09171234567"]
    )
    address: str | None = Field(default=None, max_length=255)
    license_number: str | None = Field(default=None, max_length=50)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> Any:
        if value is None:
            return value
        if not isinstance(value, str):
            return value
        return _clean_email(value) or value

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        return _clean_phone(value)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        return _clean_username(value)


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
    username: str | None = Field(default=None, max_length=50)
    # Email, optional.
    email: str | None = Field(default=None, min_length=5, max_length=120)
    # Phone, optional.
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=255)
    license_number: str | None = Field(default=None, max_length=50)
    role: str | None = Field(default=None, pattern="^(customer|staff|admin)$")
    is_active: bool | None = None
    status: str | None = Field(default=None, pattern="^(active|inactive|suspended)$")
    preferences: dict[str, Any] | None = None

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> Any:
        if value is None:
            return value
        if not isinstance(value, str):
            return value
        return _clean_email(value) or value

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        return _clean_phone(value)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        return _clean_username(value)


# UserRead is what the API sends BACK to the client.
# It inherits the customer fields and adds what only the database knows.
class UserRead(UserBase):
    # The database id, needed by the reservation endpoints.
    id: int
    # When the row was created; it may be None right after an insert.
    created_at: datetime.datetime | None = None
    role: str
    is_active: bool
    status: str = "active"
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
