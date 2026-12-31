from django.db.models import Q

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.transfers.models import StockTransfer


def list_stock_transfers(*, company_id: str, branch_id: str, limit=None, offset: int = 0):
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    qs = (
        StockTransfer.objects.filter(company_id=company_id)
        .filter(Q(from_branch_id=branch_id) | Q(to_branch_id=branch_id))
        .select_related("from_branch", "to_branch")
        .prefetch_related("lines__source_material__stock_item")
    )
    return paginate_queryset(qs.order_by("-created_at"), limit=limit, offset=offset)
