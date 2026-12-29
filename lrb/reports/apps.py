from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """Read-only: no models, no migrations, no services (nothing is written)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.reports"
    label = "reports"
