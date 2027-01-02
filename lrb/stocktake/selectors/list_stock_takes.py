from django.db.models import Count, Q

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.stocktake.models import StockTake


def list_stock_takes(*, company_id: str, branch_id: str, limit=None, offset: int = 0):
    """Returns (items, total_count)."""
    qs = (
        StockTake.objects.filter(
            company_id=require_company_id(company_id), branch_id=require_branch_id(branch_id)
        )
        .annotate(
            line_count=Count("lines"),
            counted_count=Count("lines", filter=Q(lines__counted_quantity__isnull=False)),
        )
        .order_by("-created_at")
    )
    return paginate_queryset(qs, limit=limit, offset=offset)
