from typing import Optional

from lrb.branches.models import Branch
from lrb.core.tenancy import require_company_id


def list_branches(*, company_id: str, is_active: Optional[bool] = None):
    company_id = require_company_id(company_id)
    qs = Branch.objects.filter(company_id=company_id)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by("-is_primary", "name")
