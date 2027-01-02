# (codename, label, category). Roles are admin-defined collections of these.
PERMISSION_REGISTRY = [
    ("invoicing.view_invoice", "Can view invoices and credit notes", "invoicing"),
    ("invoicing.add_invoice", "Can draft, edit and discard invoices", "invoicing"),
    ("invoicing.issue_invoice", "Can issue invoices (also needs: record a debt)", "invoicing"),
    ("invoicing.void_invoice", "Can void issued invoices", "invoicing"),
    ("invoicing.add_credit_note", "Can raise credit notes", "invoicing"),
]
