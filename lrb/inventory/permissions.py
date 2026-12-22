# (codename, label, category). Roles are admin-defined collections of these; no role name
# is ever hardcoded anywhere in the inventory code.
PERMISSION_REGISTRY = [
    ("inventory.view_rawmaterial", "Can view raw materials", "inventory"),
    ("inventory.add_rawmaterial", "Can create raw materials", "inventory"),
    ("inventory.change_rawmaterial", "Can edit raw materials", "inventory"),
    ("inventory.delete_rawmaterial", "Can delete raw materials", "inventory"),
    ("inventory.manage_categories", "Can manage raw material categories", "inventory"),
    ("inventory.view_stock", "Can view stock movements and inventory reports", "inventory"),
    ("inventory.adjust_stock", "Can add or remove stock manually", "inventory"),
    ("inventory.record_wastage", "Can record wastage, spoilage and breakages", "inventory"),
    ("inventory.reverse_movement", "Can reverse a stock movement", "inventory"),
]
