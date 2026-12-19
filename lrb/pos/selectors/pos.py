from __future__ import annotations

from typing import Optional

from django.db.models import Q

from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.models import BranchAccess
from lrb.core.tenancy import get_current_tenant, require_company_id
from lrb.pos.constants import device_cookie_name
from lrb.pos.models import PosCredential, PosDevice, PosPairingCode
from lrb.pos.permissions import permission_for_mode
from lrb.pos.tokens import hash_device_token, hash_pairing_code


def get_device_by_token(*, token: Optional[str], company_id) -> Optional[PosDevice]:
    company_id = require_company_id(company_id)
    if not token or len(token) > 200:
        return None
    return (
        PosDevice.objects.select_related("branch", "assigned_user")
        .filter(
            token_hash=hash_device_token(token),
            company_id=company_id,
            revoked_at__isnull=True,
            branch__is_active=True,
        )
        .first()
    )


def get_device_from_request(request) -> Optional[PosDevice]:
    """The device this browser is paired as. The company comes from the host (the active
    schema), never from anything the client sends."""
    token = request.COOKIES.get(device_cookie_name())
    return get_device_by_token(token=token, company_id=get_current_tenant().pk)


def get_credential_by_handle(*, handle: str, company_id) -> Optional[PosCredential]:
    company_id = require_company_id(company_id)
    return (
        PosCredential.objects.select_related("user")
        .filter(company_id=company_id, handle__iexact=handle)
        .first()
    )


def get_credential_for_user(*, user_id, company_id) -> Optional[PosCredential]:
    company_id = require_company_id(company_id)
    return PosCredential.objects.select_related("user").filter(company_id=company_id, user_id=user_id).first()


def list_pos_roster(*, device: PosDevice, permission: Optional[str] = None) -> list[PosCredential]:
    """Who may use this device: active, assigned to the device's branch (founders always), and
    holding `permission` (default: the one this device's mode needs to sign in)."""
    company_id = require_company_id(device.company_id)
    qs = PosCredential.objects.select_related("user").filter(
        company_id=company_id, is_active=True, user__is_active=True
    )
    if device.assigned_user_id:
        qs = qs.filter(user_id=device.assigned_user_id)
    on_branch = BranchAccess.objects.filter(company_id=company_id, branch_id=device.branch_id).values("user_id")
    qs = qs.filter(Q(user_id__in=on_branch) | Q(user__is_founder=True) | Q(user__is_cofounder=True))
    needed = permission or permission_for_mode(device.mode)
    return [
        c
        for c in qs.order_by("user__first_name", "handle")
        if user_has_permission(user=c.user, codename=needed)
    ]


def list_pos_devices(*, company_id, include_revoked: bool = False):
    company_id = require_company_id(company_id)
    qs = PosDevice.objects.select_related("branch", "assigned_user").filter(company_id=company_id)
    if not include_revoked:
        qs = qs.filter(revoked_at__isnull=True)
    return qs


def get_device(*, device_id, company_id) -> Optional[PosDevice]:
    company_id = require_company_id(company_id)
    return PosDevice.objects.filter(pk=device_id, company_id=company_id).first()


def list_waitstaff(*, company_id):
    company_id = require_company_id(company_id)
    return PosCredential.objects.select_related("user").filter(company_id=company_id)


def get_pairing_code(*, code: str, company_id, for_update: bool = False) -> Optional[PosPairingCode]:
    company_id = require_company_id(company_id)
    qs = PosPairingCode.objects.filter(company_id=company_id, code_hash=hash_pairing_code(code))
    if for_update:
        qs = qs.select_for_update()
    return qs.first()
