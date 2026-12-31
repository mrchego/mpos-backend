from django.db import transaction
from django.utils import timezone

from lrb.core.tenancy import require_company_id
from lrb.notifications.models import Notification
from lrb.notifications.selectors.list_low_materials import list_low_materials


@transaction.atomic
def sync_low_stock(*, company_id) -> None:
    """Open one alert per low material and close alerts for restocked ones."""
    company_id = require_company_id(company_id)
    low = {f"low_stock:{m.pk}": m for m in list_low_materials(company_id=company_id)}
    open_alerts = Notification.objects.filter(
        company_id=company_id, key__startswith="low_stock:", resolved_at__isnull=True
    )
    open_alerts.exclude(key__in=low).update(resolved_at=timezone.now())
    existing = set(open_alerts.values_list("key", flat=True))
    Notification.objects.bulk_create(
        [
            Notification(
                company_id=company_id,
                branch_id=m.branch_id,
                key=key,
                title=f"Low stock: {m.name}"[:120],
                body=f"{m.stock_item.quantity_on_hand} {m.unit} left (reorder at {m.reorder_level}).",
                href="/dashboard/inventory",
                permission="inventory.view_rawmaterial",
            )
            for key, m in low.items()
            if key not in existing
        ],
        ignore_conflicts=True,
    )
