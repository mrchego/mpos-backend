from typing import Optional

from django.db.models import F, Q

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterial


def list_raw_materials(
    *,
    company_id: str,
    branch_id: str,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    low_stock_only: bool = False,
    limit: Optional[int] = None,
    offset: int = 0,
):
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    qs = RawMaterial.objects.select_related("stock_item", "category").filter(
        company_id=company_id, branch_id=branch_id
    )
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(code__icontains=search))
    if category_id:
        qs = qs.filter(category_id=category_id)
    if low_stock_only:
        # reorder_level 0 means "no alert", so it can never count as low.
        qs = qs.filter(reorder_level__gt=0, stock_item__quantity_on_hand__lte=F("reorder_level"))
    return paginate_queryset(qs.order_by("name"), limit=limit, offset=offset)
