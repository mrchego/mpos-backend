"""Quantities and unit costs: the two number shapes stock needs that money does not.

MoneyField (3 places, max 14 digits) is right for prices and totals but wrong for stock:
- a quantity like 0.25 kg needs 3 places, and
- a unit cost like KES 0.12 per ml must NOT be rounded to 2 places, or 400 ml of milk is
  costed at 40 or 48 instead of 48.00 -> we keep 6 places on costs and only round when
  a line TOTAL is computed.

Same rule as validate_money_amount: refuse bad input, never silently round the client's value.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from lrb.core.exceptions import AppValidationError

QUANTITY_MAX_DIGITS = 14
QUANTITY_PLACES = 3
UNIT_COST_MAX_DIGITS = 18
UNIT_COST_PLACES = 6

_QUANTUM_QTY = Decimal(1).scaleb(-QUANTITY_PLACES)
_QUANTUM_COST = Decimal(1).scaleb(-UNIT_COST_PLACES)
_MAX_QTY = Decimal(10) ** (QUANTITY_MAX_DIGITS - QUANTITY_PLACES)
_MAX_COST = Decimal(10) ** (UNIT_COST_MAX_DIGITS - UNIT_COST_PLACES)


def _clean(value, *, field: str, label: str) -> Decimal:
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise AppValidationError(message=f"Enter a valid {label}.", field=field)
    if not number.is_finite():  # NaN / Infinity would crash comparisons -> HTTP 500
        raise AppValidationError(message=f"Enter a valid {label}.", field=field)
    return number


def _places(number: Decimal) -> int:
    return max(0, -number.normalize().as_tuple().exponent)  # type: ignore[operator]


def quantize_quantity(value: Decimal) -> Decimal:
    return value.quantize(_QUANTUM_QTY, rounding=ROUND_HALF_UP)


def quantize_unit_cost(value: Decimal) -> Decimal:
    return value.quantize(_QUANTUM_COST, rounding=ROUND_HALF_UP)


def validate_quantity(
    *, value, field: str = "quantity", allow_zero: bool = False
) -> Decimal:
    number = _clean(value, field=field, label="quantity")
    if number < 0:
        raise AppValidationError(message="Quantity cannot be negative.", field=field)
    if number == 0 and not allow_zero:
        raise AppValidationError(
            message="Quantity must be greater than zero.", field=field
        )
    if number >= _MAX_QTY:
        raise AppValidationError(message="Quantity is too large.", field=field)
    if _places(number) > QUANTITY_PLACES:
        raise AppValidationError(
            message=f"Quantity allows at most {QUANTITY_PLACES} decimal places.",
            field=field,
        )
    return quantize_quantity(number)


def validate_unit_cost(*, value, field: str = "unit_cost") -> Decimal:
    number = _clean(value, field=field, label="cost")
    if number < 0:
        raise AppValidationError(message="Cost cannot be negative.", field=field)
    if number >= _MAX_COST:
        raise AppValidationError(message="Cost is too large.", field=field)
    if _places(number) > UNIT_COST_PLACES:
        raise AppValidationError(
            message=f"Cost allows at most {UNIT_COST_PLACES} decimal places.",
            field=field,
        )
    return quantize_unit_cost(number)
