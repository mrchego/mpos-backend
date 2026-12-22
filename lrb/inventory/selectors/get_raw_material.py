from typing import Optional

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterial


def get_raw_material(
    *, raw_material_id: str, company_id: str, branch_id: str, for_update: bool = False
) -> Optional[RawMaterial]:
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    qs = RawMaterial.objects.select_related("stock_item", "category").filter(
        pk=raw_material_id, company_id=company_id, branch_id=branch_id
    )
    if for_update:
        # of=("self",): lock the raw material only. select_for_update on a query with
        # LEFT JOINs (nullable category) is rejected by Postgres without it.
        qs = qs.select_for_update(of=("self", "stock_item"))
    return qs.first()
