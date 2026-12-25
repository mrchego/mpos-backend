# (codename, label, category). Roles are admin-defined collections of these.
# pos.sell / pos.take_payment / pos.view_kitchen / pos.manage_shift already live in lrb.pos.
PERMISSION_REGISTRY = [
    ("sales.view_sales", "Can view orders, payments and shift reports", "sales"),
    ("sales.manage_all_tabs", "Can add to and cancel on other waiters' tabs", "sales"),
    ("sales.void_order", "Can cancel items the kitchen has already started", "sales"),
    ("sales.close_any_shift", "Can close a shift someone else opened", "sales"),
]
