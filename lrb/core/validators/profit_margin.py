from decimal import Decimal, InvalidOperation

from lrb.core.exceptions import AppValidationError

_TWO_PLACES = Decimal("0.01")


def validate_profit_margin(*, value) -> Decimal:
    try:
        margin = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise AppValidationError(
            message="Profit margin must be a number.", field="profit_margin_percent"
        )
    if not margin.is_finite() or margin < 0 or margin > 100:
        raise AppValidationError(
            message="Profit margin must be between 0 and 100 percent.",
            field="profit_margin_percent",
        )
    return margin.quantize(_TWO_PLACES)
