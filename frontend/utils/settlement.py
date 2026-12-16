"""Final return settlement calculation shared by the return dialog."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable

from utils.formatters import money_value
from utils.models import FUEL_CHARGES, LATE_FEE_PER_HOUR, normalize_fuel_level


def late_fee_for_minutes(minutes: int) -> tuple[int, int]:
    """Return (chargeable_hours, late_fee). Part of an hour counts as one hour."""
    clean = max(0, int(minutes or 0))
    if clean <= 0:
        return 0, 0
    hours = math.ceil(clean / 60)
    return hours, hours * LATE_FEE_PER_HOUR


@dataclass(frozen=True)
class SettlementBreakdown:
    """Every amount shown in the return and settlement dialog."""

    outstanding_balance: int
    late_enabled: bool
    late_minutes: int
    late_hours: int
    late_fee: int
    fuel_level: str
    fuel_fee: int
    other_fees: int
    total_payable: int
    deposit_held: int
    deposit_applied: int
    deposit_refund: int
    additional_payment: int
    refund_deposit: bool


def calculate_settlement(
    outstanding_balance: int,
    late_enabled: bool,
    late_minutes: int,
    fuel_level: str | None,
    other_fees: int,
    deposit_held: int,
    refund_deposit: bool = True,
) -> SettlementBreakdown:
    """Compute charges, deposit deduction, refund and any additional payment."""
    level = normalize_fuel_level(fuel_level)
    fuel_fee = FUEL_CHARGES[level]
    minutes = max(0, int(late_minutes or 0)) if late_enabled else 0
    hours, late_fee = late_fee_for_minutes(minutes)
    outstanding = max(0, int(outstanding_balance or 0))
    other = max(0, int(other_fees or 0))
    total_payable = outstanding + late_fee + fuel_fee + other
    held = max(0, int(deposit_held or 0))
    deposit_applied = min(held, total_payable)
    additional_payment = total_payable - deposit_applied
    deposit_refund = (held - deposit_applied) if refund_deposit else 0
    return SettlementBreakdown(
        outstanding_balance=outstanding,
        late_enabled=bool(late_enabled),
        late_minutes=minutes,
        late_hours=hours,
        late_fee=late_fee,
        fuel_level=level,
        fuel_fee=fuel_fee,
        other_fees=other,
        total_payable=total_payable,
        deposit_held=held,
        deposit_applied=deposit_applied,
        deposit_refund=deposit_refund,
        additional_payment=additional_payment,
        refund_deposit=bool(refund_deposit),
    )


def deposit_held_from_payments(payments: Iterable[dict[str, Any]] | None) -> int:
    """Return the security deposit still held for a reservation."""
    collected = 0
    released = 0
    for payment in payments or []:
        if not isinstance(payment, dict):
            continue
        try:
            amount = money_value(payment.get("amount") or 0)
        except (TypeError, ValueError):
            continue
        kind = str(payment.get("payment_type") or "")
        notes = str(payment.get("notes") or "").lower()
        if kind == "deposit" and str(payment.get("status") or "") == "paid":
            collected += amount
        elif kind == "refund" and "deposit" in notes:
            released += amount
    return max(0, collected - released)
