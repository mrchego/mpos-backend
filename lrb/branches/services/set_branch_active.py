from django.db import transaction

from lrb.branches.selectors.get_branch import get_branch
from lrb.core.exceptions import (
    ApplicationError,
    BusinessRuleViolationError,
    ErrorCode,
)


@transaction.atomic
def set_branch_active(*, branch_id, company_id, is_active: bool):
    """Branches are never deleted (their sales history must stay); they are switched off."""
    branch = get_branch(branch_id=branch_id, company_id=company_id, for_update=True)
    if not branch:
        raise ApplicationError(message="Branch not found.", code=ErrorCode.VALIDATION_ERROR)
    if branch.is_primary and not is_active:
        raise BusinessRuleViolationError(
            message="The primary branch cannot be deactivated. Make another branch primary first.",
            code=ErrorCode.BUSINESS_RULE,
        )
    branch.is_active = is_active
    branch.save(update_fields=["is_active", "updated_at"])
    return branch
