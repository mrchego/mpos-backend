from django.db.models import Count

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.products.models import ProductCategory


def list_categories(*, company_id: str, branch_id: str):
    return (
        ProductCategory.objects.filter(
            company_id=require_company_id(company_id),
            branch_id=require_branch_id(branch_id),
        )
        .annotate(product_count=Count("products"))
        .order_by("name")
    )
