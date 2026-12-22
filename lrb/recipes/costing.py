"""Pure recipe maths over already-loaded rows (no queries)."""
from decimal import ROUND_FLOOR, Decimal

from lrb.core.quantity import quantize_unit_cost


def unit_cost_of(raw_material) -> Decimal:
    # Never bought yet -> fall back to the expected buying price.
    return raw_material.stock_item.average_cost or raw_material.buying_price


def cost_per_portion(recipe) -> Decimal:
    batch = sum((l.quantity * unit_cost_of(l.raw_material) for l in recipe.lines.all()), Decimal(0))
    return quantize_unit_cost(batch / recipe.yield_quantity)


def portions_available(recipe) -> int:
    counts = [
        (max(l.raw_material.stock_item.quantity_on_hand, Decimal(0)) * recipe.yield_quantity / l.quantity)
        .to_integral_value(rounding=ROUND_FLOOR)
        for l in recipe.lines.all()
    ]
    return int(min(counts, default=0))
