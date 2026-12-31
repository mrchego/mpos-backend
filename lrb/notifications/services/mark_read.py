from django.db import transaction

from lrb.notifications.models import NotificationRead
from lrb.notifications.selectors.visible_notifications import visible_notifications


@transaction.atomic
def mark_read(*, company_id, branch_id, user, notification_id=None) -> None:
    """notification_id=None marks everything this user can see."""
    qs = visible_notifications(company_id=company_id, branch_id=branch_id, user=user)
    if notification_id:
        qs = qs.filter(pk=notification_id)
    NotificationRead.objects.bulk_create(
        [NotificationRead(notification=n, user=user) for n in qs.filter(is_read=False)],
        ignore_conflicts=True,
    )
