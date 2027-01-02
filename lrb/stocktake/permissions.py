# (codename, label, category). Roles are admin-defined collections of these.
PERMISSION_REGISTRY = [
    ("stocktake.view_stocktake", "Can view stock takes", "inventory"),
    ("stocktake.add_stocktake", "Can start a stock take and enter counts", "inventory"),
    ("stocktake.post_stocktake", "Can see variances, post and cancel stock takes", "inventory"),
]
