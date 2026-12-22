from typing import Optional

from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.quantity import validate_quantity, validate_unit_cost
from lrb.core.units import get_unit
from lrb.inventory.models import RawMaterialCategory, StockMovement
from lrb.inventory.selectors.get_raw_material import get_raw_material
from lrb.inventory.services._common import clean_name, raise_friendly_raw_material_integrity_error


@transaction.atomic
def update_raw_material(
    *,
    raw_material_id: str,
    company_id: str,
    branch_id: str,
    name: Optional[str] = None,
    code: Optional[str] = None,
    unit: Optional[str] = None,
    category_id: Optional[str] = None,
    clear_category: bool = False,
    buying_price=None,
    reorder_level=None,
    is_active: Optional[bool] = None,
):
    raw_material = get_raw_material(
        raw_material_id=raw_material_id,
        company_id=company_id,
        branch_id=branch_id,
        for_update=True,
    )
    if raw_material is None:
        raise AppValidationError(message="Raw material not found.", field="raw_material_id")

    if name is not None:
        raw_material.name = clean_name(name)
    if code is not None:
        code = code.strip()
        if not code:
            raise AppValidationError(message="Code is required.", field="code")
        raw_material.code = code
    if buying_price is not None:
        raw_material.buying_price = validate_unit_cost(value=buying_price, field="buying_price")
    if reorder_level is not None:
        raw_material.reorder_level = validate_quantity(
            value=reorder_level, field="reorder_level", allow_zero=True
        )
    if is_active is not None:
        raw_material.is_active = is_active

    if clear_category:
        raw_material.category = None
    elif category_id:
        category = RawMaterialCategory.objects.filter(pk=category_id, company_id=company_id).first()
        if category is None:
            raise AppValidationError(message="Category not found.", field="category_id")
        raw_material.category = category

    if unit is not None and unit.strip() != raw_material.stock_item.unit:
        new_unit = get_unit(unit).code
        # Stock already counted in kg cannot silently become "grams": every old quantity
        # would be 1000x wrong. Only a material with no history may change its unit.
        if StockMovement.objects.filter(stock_item=raw_material.stock_item).exists():
            raise BusinessRuleViolationError(
                message="The unit cannot change once the material has stock history."
            )
        raw_material.stock_item.unit = new_unit
        raw_material.stock_item.save(update_fields=["unit", "updated_at"])

    try:
        raw_material.save()
    except IntegrityError as e:
        raise_friendly_raw_material_integrity_error(e)
    return raw_material
