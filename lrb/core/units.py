"""Units of measure, shared by inventory now and by recipes / purchasing later.

Why a fixed list and not free text (the old screen's "Uom" box): a recipe that says
"400 ml milk" can only be deducted from stock kept in litres if the system KNOWS
1 l = 1000 ml. Free text ("ltr", "Litre", "L") makes that impossible.

Every unit belongs to a dimension (count / mass / volume) and has a factor to that
dimension's base unit. Conversion is only allowed inside one dimension: grams <-> kilograms
yes, grams <-> millilitres no (that needs a per-material density, a later feature).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from lrb.core.exceptions import AppValidationError


class Dimension(str, Enum):
    COUNT = "count"
    MASS = "mass"
    VOLUME = "volume"


@dataclass(frozen=True)
class Unit:
    code: str
    label: str
    dimension: Dimension
    to_base: Decimal  # how many BASE units one of this unit is


UNITS: dict[str, Unit] = {
    u.code: u
    for u in (
        Unit("pcs", "Pieces", Dimension.COUNT, Decimal(1)),
        Unit("g", "Grams", Dimension.MASS, Decimal(1)),
        Unit("kg", "Kilograms", Dimension.MASS, Decimal(1000)),
        Unit("ml", "Millilitres", Dimension.VOLUME, Decimal(1)),
        Unit("l", "Litres", Dimension.VOLUME, Decimal(1000)),
    )
}

UNIT_CHOICES = [(u.code, u.label) for u in UNITS.values()]
MAX_UNIT_CODE_LENGTH = max(len(code) for code in UNITS)


def get_unit(code: str, *, field: str = "unit") -> Unit:
    unit = UNITS.get((code or "").strip())
    if unit is None:
        raise AppValidationError(message="Choose a valid unit of measure.", field=field)
    return unit


def convert_quantity(quantity: Decimal, *, from_unit: str, to_unit: str) -> Decimal:
    """Exact conversion (no rounding: the caller decides where to round)."""
    source, target = get_unit(from_unit), get_unit(to_unit)
    if source.dimension is not target.dimension:
        raise AppValidationError(
            message=f"Cannot convert {source.label.lower()} to {target.label.lower()}.",
            field="unit",
        )
    return quantity * source.to_base / target.to_base
