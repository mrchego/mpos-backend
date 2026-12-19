from typing import List, Optional

import strawberry

from lrb.authorization.decorators import require_permission
from lrb.core.exceptions import AppPermissionDeniedError
from lrb.core.tenancy import get_current_tenant
from lrb.pos.graphql.mappers import device_row, device_status, pos_session, waiter_row
from lrb.pos.graphql.types import (
    PosDeviceStatusType,
    PosDeviceType,
    PosRosterEntryType,
    PosSessionType,
    PosWaiterType,
)
from lrb.pos.guards import get_pos_context, require_pos_permission
from lrb.pos.permissions import PERSONAL_PERMISSION, STATION_PERMISSION
from lrb.pos.constants import SURFACE_KEY, SURFACE_POS
from lrb.pos.mappers_roster import roster_entries
from lrb.pos.selectors.pos import get_device_from_request, list_pos_devices, list_waitstaff


@strawberry.type
class PosQuery:
    # ---- the paired browser (no sign-in needed) -------------------------------------------
    @strawberry.field
    def pos_device_status(self, info: strawberry.Info) -> PosDeviceStatusType:
        get_current_tenant()
        return device_status(get_device_from_request(info.context.request))

    @strawberry.field
    def pos_roster(self, info: strawberry.Info) -> List[PosRosterEntryType]:
        """Names to tap on the sign-in screen. Only a paired device may see them."""
        device = get_device_from_request(info.context.request)
        if device is None:
            raise AppPermissionDeniedError("This device is not paired.")
        return roster_entries(device=device)

    # ---- signed-in POS session --------------------------------------------------------------
    @strawberry.field
    def pos_session(self, info: strawberry.Info) -> Optional[PosSessionType]:
        request = info.context.request
        if not request.user.is_authenticated or request.session.get(SURFACE_KEY) != SURFACE_POS:
            return None
        ctx = get_pos_context(info)
        return pos_session(user=ctx.user, device=ctx.device)

    @strawberry.field
    @require_pos_permission(STATION_PERMISSION)
    def pos_acting_roster(self, info: strawberry.Info) -> List[PosRosterEntryType]:
        """Shared terminal only: the waiters who can post an order under their own PIN."""
        ctx = get_pos_context(info)
        if ctx.device.mode != "station":
            raise AppPermissionDeniedError("This device doesn't post on behalf of other waiters.")
        return roster_entries(device=ctx.device, permission=PERSONAL_PERMISSION)

    # ---- back office ------------------------------------------------------------------------
    @strawberry.field
    @require_permission("pos.manage_devices")
    def pos_devices(self, info: strawberry.Info, include_revoked: bool = False) -> List[PosDeviceType]:
        company_id = info.context.request.user.company_id
        return [device_row(d) for d in list_pos_devices(company_id=company_id, include_revoked=include_revoked)]

    @strawberry.field
    @require_permission("pos.manage_waitstaff")
    def pos_waitstaff(self, info: strawberry.Info) -> List[PosWaiterType]:
        company_id = info.context.request.user.company_id
        return [waiter_row(c) for c in list_waitstaff(company_id=company_id)]
