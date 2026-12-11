from django.db import transaction

from lrb.branches.models import Branch
from lrb.branches.selectors.get_branch import get_branch
from lrb.core.exceptions import (
    ApplicationError,
    BusinessRuleViolationError,
    ErrorCode,
)


@transaction.atomic
def set_primary_branch(*, branch_id, company_id):
    branch = get_branch(branch_id=branch_id, company_id=company_id, for_update=True)
    if not branch:
        raise ApplicationError(message="Branch not found.", code=ErrorCode.VALIDATION_ERROR)
    if not branch.is_active:
        raise BusinessRuleViolationError(
            message="Activate the branch before making it primary.", code=ErrorCode.BUSINESS_RULE
        )
    if branch.is_primary:
        return branch
    # Unset first: the one-primary-per-company constraint is checked per statement.
    Branch.objects.filter(company_id=company_id, is_primary=True).update(is_primary=False)
    branch.is_primary = True
    branch.save(update_fields=["is_primary", "updated_at"])
    return branch
