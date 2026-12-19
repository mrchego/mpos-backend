from __future__ import annotations

from dataclasses import dataclass
from functools import wraps

from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.core.exceptions import AppPermissionDeniedError, ApplicationError, ErrorCode
from lrb.core.tenancy import assert_company_active
from lrb.pos.constants import SESSION_DEVICE_KEY, SURFACE_KEY, SURFACE_POS
from lrb.pos.models import PosDevice
from lrb.pos.selectors.pos import get_device_from_request


@dataclass(frozen=True)
class PosContext:
    user: object
    device: PosDevice
    branch_id: str


def get_pos_context(info) -> PosContext:
    """The only way POS code learns who is calling and from where. Four locks:
    signed in, the session is a POS session, the company is active, and this browser is
    STILL paired as the same device (so revoking a device cuts it off immediately)."""
    request = info.context.request
    user = request.user
    if not user.is_authenticated or not user.company_id:
        raise AppPermissionDeniedError("Authentication required.")
    if request.session.get(SURFACE_KEY) != SURFACE_POS:
        raise AppPermissionDeniedError("Sign in at the point of sale.")
    assert_company_active(user)
    device = get_device_from_request(request)
    if device is None or request.session.get(SESSION_DEVICE_KEY) != str(device.pk):
        raise ApplicationError(
            message="This device is no longer paired. Ask a manager for a pairing code.",
            code=ErrorCode.DEVICE_NOT_PAIRED,
        )
    return PosContext(user=user, device=device, branch_id=str(device.branch_id))


def require_pos_permission(codename: str):
    """POS twin of require_permission. Back-office permissions never open POS resolvers, and
    POS sessions never open back-office ones."""

    def decorator(resolver):
        @wraps(resolver)
        def wrapper(self, info, *args, **kwargs):
            ctx = get_pos_context(info)
            if not user_has_permission(user=ctx.user, codename=codename):
                raise AppPermissionDeniedError(f"Missing permission: {codename}")
            return resolver(self, info, *args, **kwargs)

        return wrapper

    return decorator
