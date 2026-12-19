from __future__ import annotations

from typing import Iterable, Optional
from uuid import uuid4

from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.utils import timezone

from lrb.accounts.models import User
from lrb.accounts.selectors.get_user import get_user
from lrb.accounts.services.create_user import create_user
from lrb.authorization.models.role import Role
from lrb.authorization.models.user_role import UserRole
from lrb.authorization.selectors.get_user_permissions import invalidate_user_permissions_cache
from lrb.authorization.services.set_user_permissions import set_user_permissions
from lrb.branches.models import BranchAccess
from lrb.branches.services.resolve_invite_branches import resolve_invite_branches
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError
from lrb.core.tenancy import require_company_id
from lrb.pos.models import PosCredential
from lrb.pos.permissions import ALL_POS_CODENAMES, DELEGABLE_WAITER_PERMISSIONS
from lrb.pos.selectors.pos import get_credential_for_user
from lrb.pos.services.pin import verify_pin
from lrb.pos.validators import normalize_handle, validate_pin


def _require_user(*, user_id, company_id) -> User:
    user = get_user(user_id=user_id, company_id=company_id)
    if user is None or not user.is_active:
        raise AppValidationError("Staff member not found.", field="user_id")
    return user


@transaction.atomic
def create_pos_credential(*, user_id, company_id, handle: str, pin: str, must_change_pin: bool = True) -> PosCredential:
    company_id = require_company_id(company_id)
    user = _require_user(user_id=user_id, company_id=company_id)
    handle = normalize_handle(handle)
    validate_pin(pin)
    if get_credential_for_user(user_id=user.pk, company_id=company_id):
        raise AppValidationError("This person already has POS access.", field="user_id")
    try:
        with transaction.atomic():
            return PosCredential.objects.create(
                company_id=company_id,
                user=user,
                handle=handle,
                pin_hash=make_password(pin),
                must_change_pin=must_change_pin,
            )
    except IntegrityError:
        raise AppValidationError("Another waiter already uses that name.", field="handle")


@transaction.atomic
def reset_pos_pin(*, user_id, company_id, new_pin: str) -> PosCredential:
    """A manager sets a temporary PIN; the waiter must choose their own at next sign-in."""
    company_id = require_company_id(company_id)
    cred = get_credential_for_user(user_id=user_id, company_id=company_id)
    if cred is None:
        raise AppValidationError("This person has no POS access.", field="user_id")
    validate_pin(new_pin)
    cred.pin_hash = make_password(new_pin)
    cred.pin_set_at = timezone.now()
    cred.must_change_pin = True
    cred.failed_attempts = 0
    cred.locked_until = None
    cred.save()
    return cred


def change_own_pin(*, user, current_pin: str, new_pin: str) -> PosCredential:
    """Not atomic: the current-PIN check records failures and must survive the exception."""
    cred = get_credential_for_user(user_id=user.pk, company_id=user.company_id)
    if cred is None:
        raise AppPermissionDeniedError("This account has no POS access.")
    verify_pin(credential=cred, pin=current_pin)
    validate_pin(new_pin)
    if new_pin == current_pin:
        raise AppValidationError("Choose a different PIN from your current one.", field="new_pin")
    with transaction.atomic():
        cred.pin_hash = make_password(new_pin)
        cred.pin_set_at = timezone.now()
        cred.must_change_pin = False
        cred.save()
    return cred


@transaction.atomic
def set_pos_access_active(*, user_id, company_id, is_active: bool) -> PosCredential:
    company_id = require_company_id(company_id)
    cred = get_credential_for_user(user_id=user_id, company_id=company_id)
    if cred is None:
        raise AppValidationError("This person has no POS access.", field="user_id")
    cred.is_active = is_active
    cred.save(update_fields=["is_active", "updated_at"])
    return cred


@transaction.atomic
def unlock_pos_credential(*, user_id, company_id) -> PosCredential:
    company_id = require_company_id(company_id)
    cred = get_credential_for_user(user_id=user_id, company_id=company_id)
    if cred is None:
        raise AppValidationError("This person has no POS access.", field="user_id")
    cred.failed_attempts = 0
    cred.locked_until = None
    cred.save(update_fields=["failed_attempts", "locked_until", "updated_at"])
    return cred


def _check_grantable(*, actor: User, codenames: set[str]) -> None:
    unknown = codenames - ALL_POS_CODENAMES
    if unknown:
        raise AppValidationError("Waitstaff can only be given POS permissions.", field="permission_codenames")
    if actor.has_founder_access:
        return
    forbidden = codenames - DELEGABLE_WAITER_PERMISSIONS
    if forbidden:
        raise AppPermissionDeniedError("Only a founder can grant: " + ", ".join(sorted(forbidden)))


@transaction.atomic
def create_waiter(
    *,
    actor: User,
    company_id,
    first_name: str,
    last_name: str,
    handle: str,
    pin: str,
    phone: Optional[str] = None,
    role_id: Optional[str] = None,
    permission_codenames: Iterable[str] = (),
    branch_ids: Optional[Iterable[str]] = None,
) -> PosCredential:
    """A staff member who can sign in to the POS only. They are an ordinary company user with
    `can_login=False` (so the back office is closed to them) plus a name + PIN."""
    company_id = require_company_id(company_id)
    codenames = set(permission_codenames)
    _check_grantable(actor=actor, codenames=codenames)
    branches = resolve_invite_branches(company_id=company_id, branch_ids=branch_ids)
    handle = normalize_handle(handle)
    validate_pin(pin)

    role = None
    if role_id:
        role = Role.objects.filter(pk=role_id, company_id=company_id).first()
        if role is None:
            raise AppValidationError("Role not found.", field="role_id", )
        if not actor.has_founder_access:
            extra = set(role.permissions.values_list("codename", flat=True)) - DELEGABLE_WAITER_PERMISSIONS
            if extra:
                raise AppPermissionDeniedError("That role grants permissions only a founder can hand out.")

    user = create_user(
        # Never shown or used for sign-in: User.email is required, and unique per company.
        email=f"waiter-{uuid4().hex[:12]}@pos.invalid",
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        phone=phone or None,
        company=actor.company,
        can_login=False,
        is_active=True,
    )
    BranchAccess.objects.bulk_create(
        [BranchAccess(company_id=company_id, branch=b, user=user) for b in branches]
    )
    if role is not None:
        UserRole.objects.create(user=user, role=role)
    if codenames:
        set_user_permissions(user_id=str(user.pk), company_id=str(company_id), permission_codenames=codenames)
    invalidate_user_permissions_cache(user_id=str(user.pk))
    return create_pos_credential(user_id=user.pk, company_id=company_id, handle=handle, pin=pin)
