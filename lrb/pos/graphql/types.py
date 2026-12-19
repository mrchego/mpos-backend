from datetime import datetime
from typing import List, Optional

import strawberry


@strawberry.type
class PosDeviceStatusType:
    """What an unsigned-in browser may learn about itself. No staff, no IDs of people."""
    paired: bool
    device_name: Optional[str] = None
    mode: Optional[str] = None
    branch_name: Optional[str] = None
    assigned_to_name: Optional[str] = None


@strawberry.type
class PosRosterEntryType:
    handle: str
    display_name: str


@strawberry.type
class PosSessionType:
    user_id: strawberry.ID
    display_name: str
    handle: str
    mode: str
    device_id: strawberry.ID
    device_name: str
    branch_id: strawberry.ID
    branch_name: str
    permissions: List[str]
    can_act_for_waiters: bool
    must_change_pin: bool


@strawberry.type
class PosDeviceType:
    id: strawberry.ID
    name: str
    mode: str
    branch_id: strawberry.ID
    branch_name: str
    assigned_user_id: Optional[strawberry.ID]
    assigned_user_name: Optional[str]
    is_active: bool
    last_seen_at: Optional[datetime]
    created_at: datetime


@strawberry.type
class PosPairingCodeType:
    code: str
    expires_at: datetime
    name: str
    mode: str


@strawberry.type
class PosWaiterType:
    user_id: strawberry.ID
    first_name: str
    last_name: str
    handle: str
    is_active: bool
    is_locked: bool
    locked_until: Optional[datetime]
    must_change_pin: bool
    created_at: datetime


@strawberry.type
class PosActingApprovalType:
    token: str
    waiter_name: str
    expires_in_seconds: int
