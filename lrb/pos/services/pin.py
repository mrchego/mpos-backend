from __future__ import annotations

import functools
import math
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone

from lrb.core.exceptions import ApplicationError, ErrorCode
from lrb.pos.constants import MAX_FAILED_PIN_ATTEMPTS, PIN_LOCK_SECONDS
from lrb.pos.models import PosCredential


def invalid_credentials() -> ApplicationError:
    return ApplicationError(message="Wrong name or PIN.", code=ErrorCode.INVALID_CREDENTIALS)


@functools.cache
def _dummy_hash() -> str:
    return make_password("not-a-real-pin")


def burn_dummy_check(pin: str) -> None:
    """Spend the same time a real check would, so 'no such waiter' and 'wrong PIN' cannot be
    told apart by how long the answer takes."""
    check_password(pin if isinstance(pin, str) else "", _dummy_hash())


def _record_failure(credential: PosCredential) -> None:
    # Own transaction: this must be saved even though the caller is about to raise.
    with transaction.atomic():
        row = PosCredential.objects.select_for_update().get(pk=credential.pk)
        row.failed_attempts += 1
        if row.failed_attempts >= MAX_FAILED_PIN_ATTEMPTS:
            row.locked_until = timezone.now() + timedelta(seconds=PIN_LOCK_SECONDS)
            row.failed_attempts = 0
        row.save(update_fields=["failed_attempts", "locked_until", "updated_at"])


def verify_pin(*, credential: PosCredential, pin: str) -> None:
    """Raise unless `pin` is this credential's PIN. Counts failures and locks. NOT atomic on
    purpose: the failure counter has to survive the exception."""
    now = timezone.now()
    if credential.locked_until and credential.locked_until > now:
        minutes = max(1, math.ceil((credential.locked_until - now).total_seconds() / 60))
        raise ApplicationError(
            message=f"Too many wrong PINs. Try again in {minutes} min, or ask a manager to unlock you.",
            code=ErrorCode.ACCOUNT_LOCKED,
        )
    if isinstance(pin, str) and pin.isascii() and pin.isdigit() and check_password(pin, credential.pin_hash):
        if credential.failed_attempts or credential.locked_until:
            PosCredential.objects.filter(pk=credential.pk).update(failed_attempts=0, locked_until=None)
        return
    _record_failure(credential)
    raise invalid_credentials()
