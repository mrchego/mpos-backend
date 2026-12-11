from lrb.core.exceptions import AppPermissionDeniedError


def require_branch_id(branch_id) -> str:
    """Fail closed, exactly like require_company_id: a missing branch must never mean
    'every branch'. Call at the top of every branch-scoped selector and service."""
    if not branch_id:
        raise AppPermissionDeniedError(message="No branch context.")
    return str(branch_id)
