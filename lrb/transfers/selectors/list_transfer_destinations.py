from lrb.branches.models import Branch
from lrb.core.tenancy import require_company_id


def list_transfer_destinations(*, company_id: str, from_branch_id: str):
    company_id = require_company_id(company_id)
    return (
        Branch.objects.filter(company_id=company_id, is_active=True)
        .exclude(pk=from_branch_id)
        .order_by("name")
    )
