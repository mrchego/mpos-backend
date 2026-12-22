"""The ONLY way stock changes.

Purchases, sales usage, wastage, transfers, stock takes - every one of them ends up here.
That is what keeps quantity_on_hand, average_cost and the ledger from ever disagreeing:
there is exactly one place that writes them, and it does so while holding a row lock.
"""
from datetime import timedelta
from decimal import Decimal
from typing import Optional

from django.db import transaction
from django.utils import timezone

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.quantity import validate_quantity, validate_unit_cost
from lrb.core.tenancy import require_company_id
from lrb.inventory.costing import weighted_average_cost
from lrb.inventory.models import (
    INBOUND_TYPES,
    OUTBOUND_TYPES,
    MovementType,
    StockItem,
    StockMovement,
)

# Types whose cost is a real price somebody paid, so the caller must say what it was.
_COST_REQUIRED = frozenset({MovementType.OPENING, MovementType.PURCHASE})
_CLOCK_SKEW = timedelta(minutes=5)


@transaction.atomic
def post_stock_movement(
    *,
    company_id: str,
    branch_id: str,
    stock_item_id: str,
    movement_type: str,
    quantity,
    unit_cost=None,
    occurred_at=None,
    reference_type: str = "",
    reference_id=None,
    note: str = "",
    user=None,
    allow_negative: bool = False,
    reverses: Optional[StockMovement] = None,
) -> StockMovement:
    """Post one movement. `quantity` is always the positive amount; the type decides the sign.

    Outbound movements are costed at the item's CURRENT average cost (the caller cannot
    choose it - nobody may pick the cost of goods they consume). Inbound movements move
    the average. Cost averaging follows POSTING order, not occurred_at: backdating a
    movement does not rewrite history.
    """
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)

    try:
        movement_type = MovementType(movement_type)
    except ValueError:
        raise AppValidationError(message="Unknown movement type.", field="movement_type")

    amount = validate_quantity(value=quantity, field="quantity")

    when = occurred_at or timezone.now()
    if when > timezone.now() + _CLOCK_SKEW:
        raise AppValidationError(
            message="A stock movement cannot be dated in the future.", field="occurred_at"
        )
    if len(reference_type) > 40:
        raise AppValidationError(message="Reference type is too long.", field="reference_type")

    # Lock the row FIRST: two tills selling the last litre of milk must queue here.
    item = (
        StockItem.objects.select_for_update()
        .filter(pk=stock_item_id, company_id=company_id, branch_id=branch_id)
        .first()
    )
    if item is None:
        raise AppValidationError(message="Stock item not found.", field="stock_item")

    if movement_type is MovementType.REVERSAL:
        if reverses is None:
            raise AppValidationError(message="Nothing to reverse.", field="reverses")
        sign = -1 if reverses.quantity > 0 else 1
        cost = reverses.unit_cost if sign > 0 else item.average_cost
    elif movement_type in INBOUND_TYPES:
        sign = 1
        if unit_cost is None:
            if movement_type in _COST_REQUIRED:
                raise AppValidationError(message="Enter the cost per unit.", field="unit_cost")
            cost = item.average_cost  # an addition with no price is valued at what we hold
        else:
            cost = validate_unit_cost(value=unit_cost)
    elif movement_type in OUTBOUND_TYPES:
        sign = -1
        cost = item.average_cost
    else:  # pragma: no cover - the enum is closed
        raise AppValidationError(message="Unknown movement type.", field="movement_type")

    new_quantity = item.quantity_on_hand + sign * amount
    if new_quantity < 0 and not allow_negative:
        raise BusinessRuleViolationError(
            message=(
                f"Not enough stock: {item.quantity_on_hand.normalize():f} {item.unit} "
                f"available, {amount.normalize():f} {item.unit} needed."
            )
        )

    if sign > 0:
        item.average_cost = weighted_average_cost(
            on_hand=item.quantity_on_hand,
            average_cost=item.average_cost,
            incoming_quantity=amount,
            incoming_cost=Decimal(cost),
        )
    item.quantity_on_hand = new_quantity
    item.save(update_fields=["quantity_on_hand", "average_cost", "updated_at"])

    return StockMovement.objects.create(
        company_id=company_id,
        branch_id=branch_id,
        stock_item=item,
        movement_type=movement_type.value,
        quantity=sign * amount,
        unit_cost=cost,
        quantity_after=new_quantity,
        occurred_at=when,
        reference_type=reference_type,
        reference_id=reference_id,
        note=(note or "").strip(),
        created_by=user,
        reverses=reverses,
    )
