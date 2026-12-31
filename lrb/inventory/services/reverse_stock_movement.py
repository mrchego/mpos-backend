from django.db import transaction

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import MovementType, StockMovement
from lrb.inventory.services.post_stock_movement import post_stock_movement


@transaction.atomic
def reverse_stock_movement(
    *, movement_id: str, company_id: str, branch_id: str, note: str, user=None,
    allow_negative: bool = False,
) -> StockMovement:
    """Undo a movement by posting its mirror image. The original row is never touched."""
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)

    note = (note or "").strip()
    if not note:
        raise AppValidationError(message="Say why this movement is being reversed.", field="note")

    original = StockMovement.objects.filter(
        pk=movement_id, company_id=company_id, branch_id=branch_id
    ).first()
    if original is None:
        raise AppValidationError(message="Stock movement not found.", field="movement_id")
    if original.reference_type == "stock_transfer":
           raise BusinessRuleViolationError(
               message="Reverse a transfer by sending the stock back."
           )
    if original.movement_type == MovementType.REVERSAL:
        raise BusinessRuleViolationError(message="A reversal cannot itself be reversed.")

    # post_stock_movement locks the stock item; checking AFTER that lock would be tighter,
    # but the OneToOne on `reverses` is the hard backstop against a double reversal.
    if StockMovement.objects.filter(reverses=original).exists():
        raise BusinessRuleViolationError(message="This movement was already reversed.")

    return post_stock_movement(
        company_id=company_id,
        branch_id=branch_id,
        stock_item_id=str(original.stock_item_id),
        movement_type=MovementType.REVERSAL,
        quantity=abs(original.quantity),
        occurred_at=None,
        reference_type=original.reference_type,
        reference_id=original.reference_id,
        note=note,
        user=user,
        allow_negative=allow_negative,
        reverses=original,
    )
