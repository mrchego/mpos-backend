from typing import Iterable

from django.db import transaction

from lrb.branches.models import Branch, BranchAccess


@transaction.atomic
def grant_branch_access(*, user, branches: Iterable[Branch]) -> None:
    """Give a non-founder user access to `branches`. Idempotent: existing rows are kept.

    Callers pass Branch objects already loaded for the user's own company.
    """
    branches = [b for b in branches if b.company_id == user.company_id]
    if not branches:
        return
    already = set(
        BranchAccess.objects.filter(
            user=user, branch_id__in=[b.pk for b in branches]
        ).values_list("branch_id", flat=True)
    )
    BranchAccess.objects.bulk_create(
        [
            BranchAccess(company_id=user.company_id, branch=b, user=user)
            for b in branches
            if b.pk not in already
        ]
    )