from decimal import Decimal
from typing import Optional

from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError
from lrb.core.quantity import validate_quantity, validate_unit_cost
from lrb.core.units import get_unit
from lrb.inventory.models import (
    MovementType,
    RawMaterial,
    RawMaterialCategory,
    StockItem,
    StockItemKind,
)
from lrb.inventory.services._common import (
    clean_name,
    raise_friendly_raw_material_integrity_error,
    require_active_branch_of_company,
)
from lrb.inventory.services.post_stock_movement import post_stock_movement


@transaction.atomic
def create_raw_material(
    *,
    company,
    branch,
    name: str,
    code: str,
    unit: str,
    category_id: Optional[str] = None,
    buying_price=Decimal(0),
    reorder_level=Decimal(0),
    opening_quantity=None,
    opening_cost=None,
    is_active: bool = True,
    user=None,
) -> RawMaterial:
    """Create the raw material AND its stock item together, with optional opening stock.

    One transaction: a raw material can never exist without the row that holds its stock.
    """
    require_active_branch_of_company(company=company, branch=branch)
    name = clean_name(name)
    code = (code or "").strip()
    if not code:
        raise AppValidationError(message="Code is required.", field="code")
    unit_code = get_unit(unit).code
    buying_price = validate_unit_cost(value=buying_price, field="buying_price")
    reorder_level = validate_quantity(value=reorder_level, field="reorder_level", allow_zero=True)

    category = None
    if category_id:
        category = RawMaterialCategory.objects.filter(pk=category_id, company=company).first()
        if category is None:
            raise AppValidationError(message="Category not found.", field="category_id")

    opening = None
    if opening_quantity is not None:
        opening = validate_quantity(value=opening_quantity, field="opening_quantity", allow_zero=True)

    try:
        stock_item = StockItem.objects.create(
            company=company, branch=branch, kind=StockItemKind.RAW_MATERIAL, unit=unit_code
        )
        raw_material = RawMaterial.objects.create(
            company=company,
            branch=branch,
            name=name,
            code=code,
            category=category,
            stock_item=stock_item,
            buying_price=buying_price,
            reorder_level=reorder_level,
            is_active=is_active,
        )
    except IntegrityError as e:
        raise_friendly_raw_material_integrity_error(e)

    if opening:
        post_stock_movement(
            company_id=str(company.pk),
            branch_id=str(branch.pk),
            stock_item_id=str(stock_item.pk),
            movement_type=MovementType.OPENING,
            quantity=opening,
            unit_cost=buying_price if opening_cost is None else opening_cost,
            reference_type="raw_material",
            reference_id=raw_material.pk,
            note="Opening stock",
            user=user,
        )
        stock_item.refresh_from_db()
        raw_material.stock_item = stock_item
    return raw_material
