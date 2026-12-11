from __future__ import annotations

from django.core.exceptions import ValidationError

from lrb.branches.models import Branch
from lrb.branches.selectors.list_user_branches import list_user_branches
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError
from lrb.core.validators.uuid import validate_uuid

# Sent by the frontend as `X-Branch-Id`. Django exposes request headers as HTTP_<NAME>.
BRANCH_META_KEY = "HTTP_X_BRANCH_ID"
_CACHE_ATTR = "_lrb_active_branch"


def get_active_branch(info, *, user) -> Branch:
    """The branch this request works in.

    The id comes from the client, so it is only a REQUEST: it is accepted only if it is one
    of the active branches this user is allowed to enter (list_user_branches), which is
    scoped to the user's own company on the server. A forged id from another company or
    another branch the user was not given is refused. With no header the user lands in their
    primary / first allowed branch.
    """
    request = info.context.request
    cached = getattr(request, _CACHE_ATTR, None)
    if cached is not None and cached[0] == user.pk:
        return cached[1]

    allowed = list_user_branches(user=user)
    raw = (request.META.get(BRANCH_META_KEY) or "").strip()

    if raw:
        try:
            validate_uuid(raw)
        except ValidationError:
            raise AppValidationError(message="Invalid branch.", field="branch")
        branch = allowed.filter(pk=raw).first()
        if branch is None:
            raise AppPermissionDeniedError(message="You do not have access to this branch.")
    else:
        branch = allowed.first()
        if branch is None:
            raise AppPermissionDeniedError(
                message="You have not been given access to a branch yet. Ask the company founder."
            )

    setattr(request, _CACHE_ATTR, (user.pk, branch))
    return branch
