from __future__ import annotations

from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.list_user_branches import list_user_branches
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError, ApplicationError, ErrorCode
from lrb.core.tenancy import assert_company_active, assert_user_in_current_tenant, require_company_id
from lrb.pos.models import PosCredential, PosDevice
from lrb.pos.permissions import permission_for_mode
from lrb.pos.selectors.pos import get_credential_by_handle
from lrb.pos.services.pin import burn_dummy_check, invalid_credentials, verify_pin
from lrb.pos.validators import normalize_handle


def pos_login(*, device: PosDevice, handle: str, pin: str) -> PosCredential:
    """Name + PIN on a paired device. NOT atomic: wrong-PIN counting must survive the raise."""
    company_id = require_company_id(device.company_id)
    cred = None
    try:
        cred = get_credential_by_handle(handle=normalize_handle(handle), company_id=company_id)
    except AppValidationError:
        pass
    if (
        cred is None
        or not cred.is_active
        or not cred.user.is_active
        or (device.assigned_user_id and device.assigned_user_id != cred.user_id)
    ):
        burn_dummy_check(pin)
        raise invalid_credentials()

    verify_pin(credential=cred, pin=pin)

    user = cred.user
    assert_user_in_current_tenant(user)
    assert_company_active(user)
    if getattr(user, "is_locked", False):
        raise ApplicationError(message="This account is locked. Ask a manager.", code=ErrorCode.ACCOUNT_LOCKED)
    # Past this point the PIN was right, so it is safe to say why access is refused.
    if not user_has_permission(user=user, codename=permission_for_mode(device.mode)):
        raise AppPermissionDeniedError("You don't have access to this terminal.")
    if not list_user_branches(user=user).filter(pk=device.branch_id).exists():
        raise AppPermissionDeniedError("You aren't assigned to this branch.")
    return cred
