from typing import Optional

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import DateRange, apply_date_range
from lrb.core.exceptions import AppValidationError
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import MovementType, StockMovement


def list_stock_movements(
    *,
    company_id: str,
    branch_id: str,
    raw_material_id: Optional[str] = None,
    movement_type: Optional[str] = None,
    occurred: Optional[DateRange] = None,
    limit: Optional[int] = None,
    offset: int = 0,
):
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    qs = StockMovement.objects.select_related(
        "stock_item", "stock_item__raw_material", "reversed_by"
    ).filter(company_id=company_id, branch_id=branch_id)
    if raw_material_id:
        qs = qs.filter(stock_item__raw_material__pk=raw_material_id)
    if movement_type:
        try:
            qs = qs.filter(movement_type=MovementType(movement_type).value)
        except ValueError:
            raise AppValidationError(message="Unknown movement type.", field="movement_type")
    qs = apply_date_range(qs, "occurred_at", date_range=occurred)
    return paginate_queryset(qs.order_by("-occurred_at", "-created_at"), limit=limit, offset=offset)
