from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.pos.graphql.types import (
    PosDeviceStatusType,
    PosDeviceType,
    PosSessionType,
    PosWaiterType,
)
from lrb.pos.models import PosCredential, PosDevice
from lrb.pos.permissions import ALL_POS_CODENAMES, STATION_PERMISSION
from lrb.pos.selectors.pos import get_credential_for_user


def full_name(user) -> str:
    return f"{user.first_name} {user.last_name}".strip()


def device_status(device: PosDevice | None) -> PosDeviceStatusType:
    if device is None:
        return PosDeviceStatusType(paired=False)
    return PosDeviceStatusType(
        paired=True,
        device_name=device.name,
        mode=device.mode,
        branch_name=device.branch.name,
        assigned_to_name=full_name(device.assigned_user) if device.assigned_user_id else None,
    )


def pos_session(*, user, device: PosDevice) -> PosSessionType:
    cred = get_credential_for_user(user_id=user.pk, company_id=user.company_id)
    # Founders hold every permission implicitly; the POS only needs to know the POS ones.
    codes = sorted(c for c in ALL_POS_CODENAMES if user_has_permission(user=user, codename=c))
    return PosSessionType(
        user_id=str(user.pk),
        display_name=full_name(user),
        handle=cred.handle if cred else "",
        mode=device.mode,
        device_id=str(device.pk),
        device_name=device.name,
        branch_id=str(device.branch_id),
        branch_name=device.branch.name,
        permissions=codes,
        can_act_for_waiters=STATION_PERMISSION in codes,
        must_change_pin=bool(cred and cred.must_change_pin),
    )


def device_row(device: PosDevice) -> PosDeviceType:
    return PosDeviceType(
        id=str(device.pk),
        name=device.name,
        mode=device.mode,
        branch_id=str(device.branch_id),
        branch_name=device.branch.name,
        assigned_user_id=str(device.assigned_user_id) if device.assigned_user_id else None,
        assigned_user_name=full_name(device.assigned_user) if device.assigned_user_id else None,
        is_active=device.is_active,
        last_seen_at=device.last_seen_at,
        created_at=device.created_at,
    )


def waiter_row(cred: PosCredential) -> PosWaiterType:
    return PosWaiterType(
        user_id=str(cred.user_id),
        first_name=cred.user.first_name,
        last_name=cred.user.last_name,
        handle=cred.handle,
        is_active=cred.is_active and cred.user.is_active,
        is_locked=cred.is_locked,
        locked_until=cred.locked_until,
        must_change_pin=cred.must_change_pin,
        created_at=cred.created_at,
    )
