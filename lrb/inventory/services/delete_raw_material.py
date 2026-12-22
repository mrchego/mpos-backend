from django.db import transaction
from django.db.models import ProtectedError

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.inventory.models import StockMovement
from lrb.inventory.selectors.get_raw_material import get_raw_material


@transaction.atomic
def delete_raw_material(*, raw_material_id: str, company_id: str, branch_id: str) -> bool:
    """Only a material that never held stock may be deleted; otherwise deactivate it.

    Deleting one with history would orphan ledger rows (and, later, recipes and purchases)
    that accounting must still be able to explain.
    """
    raw_material = get_raw_material(
        raw_material_id=raw_material_id,
        company_id=company_id,
        branch_id=branch_id,
        for_update=True,
    )
    if raw_material is None:
        raise AppValidationError(message="Raw material not found.", field="raw_material_id")

    stock_item = raw_material.stock_item
    if StockMovement.objects.filter(stock_item=stock_item).exists():
        raise BusinessRuleViolationError(
            message="This material has stock history. Deactivate it instead of deleting it."
        )
    try:
        raw_material.delete()  # first: RawMaterial.stock_item is PROTECT
        stock_item.delete()
    except ProtectedError:
        raise BusinessRuleViolationError(message="This material is still in use.")
    return True
