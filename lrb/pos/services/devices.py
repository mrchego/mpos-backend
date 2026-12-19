from __future__ import annotations

from datetime import timedelta
from typing import Optional

from django.db import transaction
from django.utils import timezone

from lrb.accounts.selectors.get_user import get_user
from lrb.branches.models import Branch
from lrb.core.exceptions import ApplicationError, AppValidationError, ErrorCode
from lrb.core.tenancy import require_company_id
from lrb.pos.constants import PAIRING_CODE_TTL_SECONDS
from lrb.pos.models import PosDevice, PosPairingCode
from lrb.pos.selectors.pos import get_credential_for_user, get_device, get_pairing_code
from lrb.pos.tokens import (
    format_pairing_code,
    hash_device_token,
    hash_pairing_code,
    new_device_token,
    new_pairing_code,
)

_BAD_CODE = "That code is wrong or has expired. Ask a manager for a new one."


@transaction.atomic
def create_pairing_code(
    *, company_id, created_by, branch_id, name: str, mode: str, assigned_user_id: Optional[str] = None
) -> tuple[PosPairingCode, str]:
    """Returns (record, code to show). The plain code exists only in this return value."""
    company_id = require_company_id(company_id)
    name = (name or "").strip()
    if not name:
        raise AppValidationError("Give the device a name, like 'Bar tablet'.", field="name")
    if mode not in PosDevice.Mode.values:
        raise AppValidationError("Choose shared terminal or personal phone.", field="mode")
    branch = Branch.objects.filter(pk=branch_id, company_id=company_id, is_active=True).first()
    if branch is None:
        raise AppValidationError("Choose one of your active branches.", field="branch_id")
    assigned = None
    if assigned_user_id:
        if mode != PosDevice.Mode.PERSONAL:
            raise AppValidationError("Only a personal phone can be assigned to one waiter.", field="assigned_user_id")
        assigned = get_user(user_id=assigned_user_id, company_id=company_id)
        if assigned is None or get_credential_for_user(user_id=assigned.pk, company_id=company_id) is None:
            raise AppValidationError("That person has no POS access yet.", field="assigned_user_id")

    code = new_pairing_code()
    record = PosPairingCode.objects.create(
        company_id=company_id,
        branch=branch,
        name=name,
        mode=mode,
        assigned_user=assigned,
        created_by=created_by,
        code_hash=hash_pairing_code(code),
        expires_at=timezone.now() + timedelta(seconds=PAIRING_CODE_TTL_SECONDS),
    )
    return record, format_pairing_code(code)


@transaction.atomic
def pair_device(*, code: str, company_id) -> tuple[PosDevice, str]:
    """Returns (device, raw token). The raw token goes into an HttpOnly cookie and is never
    stored: only its keyed hash is."""
    company_id = require_company_id(company_id)
    record = get_pairing_code(code=code, company_id=company_id, for_update=True)
    if record is None or not record.is_usable:
        raise ApplicationError(message=_BAD_CODE, code=ErrorCode.INVALID_TOKEN)
    token = new_device_token()
    device = PosDevice.objects.create(
        company_id=company_id,
        branch=record.branch,
        name=record.name,
        mode=record.mode,
        assigned_user=record.assigned_user,
        token_hash=hash_device_token(token),
        paired_by=record.created_by,
    )
    record.used_at = timezone.now()
    record.device = device
    record.save(update_fields=["used_at", "device", "updated_at"])
    return device, token


@transaction.atomic
def revoke_device(*, device_id, company_id) -> PosDevice:
    """Takes effect on the device's very next request: every POS call re-checks the device."""
    company_id = require_company_id(company_id)
    device = get_device(device_id=device_id, company_id=company_id)
    if device is None:
        raise AppValidationError("Device not found.", field="device_id")
    if device.revoked_at is None:
        device.revoked_at = timezone.now()
        device.save(update_fields=["revoked_at", "updated_at"])
    return device
