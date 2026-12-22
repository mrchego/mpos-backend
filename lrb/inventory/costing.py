"""Pure stock-costing maths. No database, no Django: easy to test, easy to trust."""
from __future__ import annotations

from decimal import Decimal

from lrb.core.quantity import quantize_unit_cost


def weighted_average_cost(
    *,
    on_hand: Decimal,
    average_cost: Decimal,
    incoming_quantity: Decimal,
    incoming_cost: Decimal,
) -> Decimal:
    """New average cost after receiving stock.

    (stock we hold x its average + stock arriving x its cost) / total stock.
    If we hold nothing (or are negative after an oversell) the old average means nothing,
    so the new average is simply the incoming cost.
    """
    if on_hand <= 0:
        return quantize_unit_cost(incoming_cost)
    total_value = on_hand * average_cost + incoming_quantity * incoming_cost
    return quantize_unit_cost(total_value / (on_hand + incoming_quantity))
