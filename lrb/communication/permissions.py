# (codename, label, category). Roles are admin-defined collections of these.
PERMISSION_REGISTRY = [
    ("communication.view_messages", "Can view sent messages and templates", "communication"),
    ("communication.send_sms", "Can send SMS (costs money)", "communication"),
    ("communication.manage_template", "Can create and edit message templates", "communication"),
]
