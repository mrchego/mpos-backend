from django.db import models

from lrb.core.money.currencies import MONEY_DECIMAL_PLACES, MONEY_MAX_DIGITS
from lrb.core.quantity import (
    QUANTITY_MAX_DIGITS,
    QUANTITY_PLACES,
    UNIT_COST_MAX_DIGITS,
    UNIT_COST_PLACES,
)

def MoneyField(**kwargs) -> models.DecimalField:
    """The one way to declare a money column: price = MoneyField().

    A factory, not a subclass, so migrations just see a plain DecimalField.
    The scale is 3 so every currency fits; which decimals are *allowed* is
    enforced per currency by validate_money_amount().
    """
    return models.DecimalField(
        max_digits=MONEY_MAX_DIGITS, decimal_places=MONEY_DECIMAL_PLACES, **kwargs
    )



def QuantityField(**kwargs) -> models.DecimalField:
    """Stock quantities: price of nothing, count of everything. 3 places (0.250 kg)."""
    return models.DecimalField(
        max_digits=QUANTITY_MAX_DIGITS, decimal_places=QUANTITY_PLACES, **kwargs
    )


def UnitCostField(**kwargs) -> models.DecimalField:
    """Cost PER UNIT of stock (KES per ml). 6 places so 0.12/ml is not rounded away.
    Every app that adds one must also call register_money_usage (currency switch)."""
    return models.DecimalField(
        max_digits=UNIT_COST_MAX_DIGITS, decimal_places=UNIT_COST_PLACES, **kwargs
    )
