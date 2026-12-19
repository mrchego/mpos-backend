"""Shared terminal: one signed-in operator, but every action is posted under the PIN of the
waiter who did it, so records and commission go to the right person.

The approval is a signed, short-lived token tied to this session and device. Nothing is
stored, and a token from another session, device or operator is rejected.
"""
from __future__ import annotations

import hashlib
from typing import Optional

from django.core import signing

from lrb.accounts.selectors.get_user import get_user
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.core.exceptions import (
    AppPermissionDeniedError,
    AppValidationError,
    ApplicationError,
    ErrorCode,
)
from lrb.pos.constants import ACTING_TTL_SECONDS, SESSION_DEVICE_KEY
from lrb.pos.models import PosDevice
from lrb.pos.permissions import PERSONAL_PERMISSION, STATION_PERMISSION
from lrb.pos.selectors.pos import get_credential_by_handle
from lrb.pos.services.pin import burn_dummy_check, invalid_credentials, verify_pin
from lrb.pos.validators import normalize_handle

_SALT = "lrb.pos.acting"


def _session_fingerprint(session_key: str) -> str:
    return hashlib.sha256(session_key.encode()).hexdigest()[:16]


def verify_acting_pin(*, session_key: str, operator, device: PosDevice, handle: str, pin: str):
    """Returns (token, waiter_user). Not atomic: wrong-PIN counting must survive the raise."""
    if device.mode != PosDevice.Mode.STATION or not user_has_permission(user=operator, codename=STATION_PERMISSION):
        raise AppPermissionDeniedError("This device doesn't post on behalf of other waiters.")
    cred = None
    try:
        cred = get_credential_by_handle(handle=normalize_handle(handle), company_id=device.company_id)
    except AppValidationError:
        pass
    if cred is None or not cred.is_active or not cred.user.is_active:
        burn_dummy_check(pin)
        raise invalid_credentials()
    verify_pin(credential=cred, pin=pin)
    waiter = cred.user
    if not user_has_permission(user=waiter, codename=PERSONAL_PERMISSION):
        raise AppPermissionDeniedError(f"{waiter.first_name} can't take orders.")
    token = signing.dumps(
        {"op": str(operator.pk), "w": str(waiter.pk), "d": str(device.pk), "s": _session_fingerprint(session_key)},
        salt=_SALT,
    )
    return token, waiter


def resolve_served_by(*, request, operator, device: PosDevice, acting_token: Optional[str]):
    """The one call order and payment services make to learn WHO gets the credit.

    Shared terminal: an approval token is required, and it names the waiter.
    Personal phone: the signed-in waiter, always (a token is ignored).
    """
    if device.mode != PosDevice.Mode.STATION:
        return operator
    if not acting_token:
        raise ApplicationError(message="Enter your PIN to continue.", code=ErrorCode.ACTING_PIN_REQUIRED)
    try:
        data = signing.loads(acting_token, salt=_SALT, max_age=ACTING_TTL_SECONDS)
    except signing.SignatureExpired:
        raise ApplicationError(message="That PIN approval expired. Enter your PIN again.", code=ErrorCode.ACTING_PIN_REQUIRED)
    except signing.BadSignature:
        raise ApplicationError(message="Enter your PIN to continue.", code=ErrorCode.ACTING_PIN_REQUIRED)
    if (
        data.get("op") != str(operator.pk)
        or data.get("d") != str(device.pk)
        or data.get("s") != _session_fingerprint(request.session.session_key or "")
        or request.session.get(SESSION_DEVICE_KEY) != str(device.pk)
    ):
        raise AppPermissionDeniedError("That PIN approval isn't valid here.")
    waiter = get_user(user_id=data["w"], company_id=operator.company_id)
    if waiter is None or not waiter.is_active:
        raise AppPermissionDeniedError("That waiter is no longer active.")
    return waiter
