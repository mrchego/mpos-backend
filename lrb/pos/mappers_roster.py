from typing import Optional

from lrb.pos.graphql.types import PosRosterEntryType
from lrb.pos.selectors.pos import list_pos_roster


def _label(user) -> str:
    return f"{user.first_name} {user.last_name[:1]}.".strip() if user.last_name else user.first_name


def roster_entries(*, device, permission: Optional[str] = None):
    return [
        PosRosterEntryType(handle=c.handle, display_name=_label(c.user))
        for c in list_pos_roster(device=device, permission=permission)
    ]
