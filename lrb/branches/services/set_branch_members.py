from typing import Iterable

from django.db import transaction

from lrb.accounts.models import User
from lrb.branches.models import BranchAccess
from lrb.branches.selectors.get_branch import get_branch
from lrb.core.exceptions import ApplicationError, AppValidationError, ErrorCode


@transaction.atomic
def set_branch_members(*, branch_id, company_id, user_ids: Iterable[str]):
    """Make `user_ids` exactly the set of non-founder users assigned to this branch."""
    branch = get_branch(branch_id=branch_id, company_id=company_id, for_update=True)
    if not branch:
        raise ApplicationError(message="Branch not found.", code=ErrorCode.VALIDATION_ERROR)

    wanted = {str(u) for u in user_ids}
    valid = {
        str(pk)
        for pk in User.objects.filter(
            company_id=company_id,
            pk__in=wanted,
            is_active=True,
            is_founder=False,
            is_cofounder=False,
        ).values_list("pk", flat=True)
    }
    if wanted - valid:
        raise AppValidationError(
            message="Some selected users are not active staff of this company.",
            field="user_ids",
        )

    current = {
        str(pk)
        for pk in BranchAccess.objects.filter(branch=branch).values_list("user_id", flat=True)
    }
    BranchAccess.objects.filter(branch=branch, user_id__in=current - valid).delete()
    BranchAccess.objects.bulk_create(
        [BranchAccess(company_id=company_id, branch=branch, user_id=u) for u in valid - current]
    )
    return branch
