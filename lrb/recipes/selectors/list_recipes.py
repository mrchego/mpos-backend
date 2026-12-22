from typing import Optional

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.recipes.models import Recipe


def recipes_for_branch(*, company_id: str, branch_id: str):
    return (
        Recipe.objects.filter(
            company_id=require_company_id(company_id), branch_id=require_branch_id(branch_id)
        )
        .select_related("product")
        .prefetch_related("lines__raw_material__stock_item")
    )


def list_recipes(
    *, company_id: str, branch_id: str, search: Optional[str] = None,
    limit: Optional[int] = None, offset: int = 0,
):
    qs = recipes_for_branch(company_id=company_id, branch_id=branch_id)
    if search:
        qs = qs.filter(product__name__icontains=search)
    return paginate_queryset(qs.order_by("product__name", "pk"), limit=limit, offset=offset)
