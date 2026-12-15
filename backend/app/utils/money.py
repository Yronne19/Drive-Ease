"""Integer money values with DECIMAL storage at the database boundary.

The application uses whole Philippine pesos as ``int`` values.  The database
continues to store monetary columns as DECIMAL(precision, 2), so the storage
format remains compatible with existing data and SQL reports.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from sqlalchemy import Numeric
from sqlalchemy.types import TypeDecorator

ZERO = Decimal("0")
CENTAVOS = Decimal("0.01")
WHOLE_PESO = Decimal("1")


def to_int_money(value: object | None) -> int:
    """Convert a peso value at an input/DB boundary to an application int."""
    if value is None:
        return 0
    if isinstance(value, bool):
        raise ValueError("Money values must be numeric")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Money values must be numeric") from exc
    if not amount.is_finite():
        raise ValueError("Money values must be finite")
    return int(amount.quantize(WHOLE_PESO, rounding=ROUND_HALF_UP))


def to_db_money(value: object | None) -> Decimal:
    """Convert an application int to the DECIMAL value stored by SQLAlchemy."""
    return Decimal(to_int_money(value)).quantize(CENTAVOS)


class MoneyType(TypeDecorator[int]):
    """Expose integer pesos in Python while storing DECIMAL pesos in SQL."""

    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int, scale: int = 2) -> None:
        self.precision = precision
        self.scale = scale
        super().__init__()

    def load_dialect_impl(self, dialect):  # type: ignore[no-untyped-def]
        return dialect.type_descriptor(Numeric(self.precision, self.scale))

    def process_bind_param(self, value, dialect):  # type: ignore[no-untyped-def]
        return to_db_money(value) if value is not None else None

    def process_result_value(self, value, dialect):  # type: ignore[no-untyped-def]
        return to_int_money(value)
