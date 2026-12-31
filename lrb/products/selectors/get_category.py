from typing import Optional

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.products.models import ProductCategory


def get_category(
    *, category_id: str, company_id: str, branch_id: str, for_update: bool = False
) -> Optional[ProductCategory]:
    qs = ProductCategory.objects.filter(
        pk=category_id,
        company_id=require_company_id(company_id),
        branch_id=require_branch_id(branch_id),
    )
    if for_update:
        qs = qs.select_for_update()
    return qs.first()
