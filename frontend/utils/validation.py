"""Central validation rules for phone numbers and driver's licenses.

All reservation forms (Admin, Staff and Customer) import these functions so the
format checks and error messages stay identical in every interface.
"""

from __future__ import annotations

import re

PHONE_PREFIX = "+639"
PHONE_PATTERN = re.compile(r"\+639\d{9}")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,50}$")
CONTACT_PHONE_PATTERN = re.compile(r"(?:09\d{9}|\+639\d{9})")
LICENSE_PATTERN = re.compile(r"[A-Za-z]\d{2}-\d{2}-\d{6}")
LICENSE_MAX_DIGITS = 10
ERROR_COLOR = "#B45D4A"


def email_error(value: str) -> str | None:
    """Return an error message for an email address, or None if valid."""
    text = (value or "").strip()
    if not text:
        return "Required"
    if not EMAIL_PATTERN.fullmatch(text):
        return "Invalid email"
    return None


def username_error(value: str, required: bool = False) -> str | None:
    """Return an error message for a username, or None if valid."""
    text = (value or "").strip()
    if not text:
        return "Required" if required else None
    if not USERNAME_PATTERN.fullmatch(text):
        return "Use 3-50 letters, numbers, dots, dashes or underscores"
    return None


def normalize_contact_phone(value: str) -> str:
    """Clean a contact number to 09XXXXXXXXX or +639XXXXXXXXX form."""
    text = "".join(ch for ch in (value or "").strip() if ch.isdigit() or ch == "+")
    if text.startswith("63") and not text.startswith("+"):
        text = "+" + text
    if text.startswith("+63") and len(text) == 12:
        return "0" + text[3:]
    return text


def contact_phone_error(value: str) -> str | None:
    """Return an error message for an optional PH mobile number."""
    text = normalize_contact_phone(value)
    if not text:
        return None
    if not CONTACT_PHONE_PATTERN.fullmatch(text):
        return "Invalid number (use 09XXXXXXXXX)"
    return None


def phone_error(value: str) -> str | None:
    """Return an error message for the mobile number, or None if it is valid."""
    text = (value or "").strip()
    if not text:
        return "Required"
    if not PHONE_PATTERN.fullmatch(text):
        return "Invalid number"
    return None


def license_error(value: str) -> str | None:
    """Return an error message for the license number, or None if it is valid."""
    text = (value or "").strip()
    if not text:
        return "Required"
    if not LICENSE_PATTERN.fullmatch(text):
        return "Invalid format"
    return None


def local_phone(value: str) -> str:
    """Return the 9 digits after +639 from a saved phone number."""
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("639"):
        digits = digits[3:]
    elif digits.startswith("09") and len(digits) >= 11:
        digits = digits[2:]
    elif digits.startswith("9") and len(digits) >= 10:
        digits = digits[-9:]
    return digits[:9]


def format_license(value: str) -> str:
    """Mask a license number as Q00-00-000000 while the user types."""
    raw = "".join(ch for ch in str(value or "").upper() if ch.isalnum())
    if not raw or not raw[0].isalpha():
        return ""
    letter = raw[0]
    digits = "".join(ch for ch in raw[1:] if ch.isdigit())[:LICENSE_MAX_DIGITS]
    formatted = letter + digits[:2]
    if len(digits) > 2:
        formatted += "-" + digits[2:4]
    if len(digits) > 4:
        formatted += "-" + digits[4:]
    return formatted
