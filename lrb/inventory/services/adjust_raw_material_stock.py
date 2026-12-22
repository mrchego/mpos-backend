from enum import Enum

from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.inventory.models import MovementType
from lrb.inventory.selectors.get_raw_material import get_raw_material
from lrb.inventory.services.post_stock_movement import post_stock_movement


class StockAdjustmentKind(str, Enum):
    ADD = "add"
    SUBTRACT = "subtract"
    WASTAGE = "wastage"


_TYPE_FOR_KIND = {
    StockAdjustmentKind.ADD: MovementType.ADDITION,
    StockAdjustmentKind.SUBTRACT: MovementType.SUBTRACTION,
    StockAdjustmentKind.WASTAGE: MovementType.WASTAGE,
}


@transaction.atomic
def adjust_raw_material_stock(
    *,
    raw_material_id: str,
    company_id: str,
    branch_id: str,
    kind: StockAdjustmentKind,
    quantity,
    note: str,
    unit_cost=None,
    occurred_at=None,
    user=None,
    allow_negative: bool = False,
):
    """Manual stock changes: found some, lost some, spilled some.

    A reason is mandatory. Unexplained manual stock changes are the classic way stock
    quietly walks out of the door, so the audit trail must always say why.
    """
    note = (note or "").strip()
    if not note:
        raise AppValidationError(message="A reason is required for stock adjustments.", field="note")

    raw_material = get_raw_material(
        raw_material_id=raw_material_id, company_id=company_id, branch_id=branch_id
    )
    if raw_material is None:
        raise AppValidationError(message="Raw material not found.", field="raw_material_id")

    return post_stock_movement(
        company_id=company_id,
        branch_id=branch_id,
        stock_item_id=str(raw_material.stock_item_id),
        movement_type=_TYPE_FOR_KIND[StockAdjustmentKind(kind)],
        quantity=quantity,
        unit_cost=unit_cost if kind == StockAdjustmentKind.ADD else None,
        occurred_at=occurred_at,
        reference_type="raw_material",
        reference_id=raw_material.pk,
        note=note,
        user=user,
        allow_negative=allow_negative,
    )
