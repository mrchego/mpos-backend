from typing import Iterable, List, Optional

from lrb.branches.models import Branch
from lrb.core.exceptions import AppValidationError
from lrb.core.tenancy import require_company_id


def resolve_invite_branches(
    *, company_id: str, branch_ids: Optional[Iterable[str]]
) -> List[Branch]:
    """Which branches a newly invited, login-enabled staff member starts in.

    - Founder picked branches  -> exactly those (must be active branches of this company).
    - Nothing picked and the company has ONE active branch (the primary) -> that branch,
      automatically.
    - Nothing picked and there are several -> the founder must choose.
    """
    company_id = require_company_id(company_id)
    active = list(
        Branch.objects.filter(company_id=company_id, is_active=True).order_by(
            "-is_primary", "name"
        )
    )
    wanted = list(dict.fromkeys(str(b) for b in (branch_ids or [])))

    if not wanted:
        if len(active) == 1:
            return active
        raise AppValidationError(
            message="Choose at least one branch for this staff member.",
            field="branch_ids",
        )

    by_id = {str(b.pk): b for b in active}
    if any(b not in by_id for b in wanted):
        raise AppValidationError(
            message="Some selected branches were not found or are inactive.",
            field="branch_ids",
        )
    return [by_id[b] for b in wanted]