from __future__ import annotations

from django.utils import timezone

from lrb.pos.constants import (
    POS_SESSION_SECONDS,
    SESSION_BRANCH_KEY,
    SESSION_DEVICE_KEY,
    SURFACE_KEY,
    SURFACE_POS,
)
from lrb.pos.models import PosDevice


def begin_pos_session(*, session, device: PosDevice) -> None:
    """Call right after django_login(). Marks this session as POS-only: the back office
    refuses it, and every POS call re-checks that the device is still paired."""
    session[SURFACE_KEY] = SURFACE_POS
    session[SESSION_DEVICE_KEY] = str(device.pk)
    session[SESSION_BRANCH_KEY] = str(device.branch_id)  # from the device, never from the client
    session.set_expiry(POS_SESSION_SECONDS)
    PosDevice.objects.filter(pk=device.pk).update(last_seen_at=timezone.now())
