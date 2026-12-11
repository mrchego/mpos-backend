from typing import Optional

from lrb.branches.models import Branch
from lrb.core.tenancy import require_company_id


def get_branch(*, branch_id: str, company_id: str, for_update: bool = False) -> Optional[Branch]:
    company_id = require_company_id(company_id)
    qs = Branch.objects.filter(pk=branch_id, company_id=company_id)
    if for_update:
        qs = qs.select_for_update()
    return qs.first()
