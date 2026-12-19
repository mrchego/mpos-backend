# (codename, label, category). Roles are admin-defined collections of these; no role name
# is ever hardcoded anywhere in the POS code.
PERMISSION_REGISTRY = [
    ("pos.sell", "Can take orders and manage customer tabs", "pos"),
    ("pos.take_payment", "Can take payments and print receipts", "pos"),
    ("pos.view_kitchen", "Can use the kitchen display", "pos"),
    ("pos.manage_shift", "Can open and close their own shift", "pos"),
    ("pos.act_for_waiters", "Can run a shared terminal (waiters post with their own PIN)", "pos"),
    ("pos.manage_devices", "Can pair and revoke POS devices", "pos"),
    ("pos.manage_waitstaff", "Can add waitstaff and reset their PINs", "pos"),
]

# What a non-founder with `pos.manage_waitstaff` may hand out. Anything else (the manage_*
# permissions, running a shared terminal) is founder-only, so a delegate can't promote themselves.
DELEGABLE_WAITER_PERMISSIONS = frozenset(
    {"pos.sell", "pos.take_payment", "pos.view_kitchen", "pos.manage_shift"}
)
ALL_POS_CODENAMES = frozenset(c for c, _, _ in PERMISSION_REGISTRY)

STATION_PERMISSION = "pos.act_for_waiters"
PERSONAL_PERMISSION = "pos.sell"


def permission_for_mode(mode: str) -> str:
    """The permission a person needs to sign in on a device of this mode."""
    return STATION_PERMISSION if mode == "station" else PERSONAL_PERMISSION
