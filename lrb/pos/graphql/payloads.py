from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError
from lrb.pos.graphql.types import (
    PosActingApprovalType,
    PosDeviceStatusType,
    PosPairingCodeType,
    PosSessionType,
    PosWaiterType,
)


@strawberry.type
class PairPosDevicePayload:
    success: bool
    status: Optional[PosDeviceStatusType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class PosLoginPayload:
    success: bool
    session: Optional[PosSessionType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class PosActingPayload:
    success: bool
    approval: Optional[PosActingApprovalType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class PosPairingCodePayload:
    success: bool
    pairing: Optional[PosPairingCodeType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class PosWaiterPayload:
    success: bool
    waiter: Optional[PosWaiterType] = None
    errors: Optional[List[MutationError]] = None
