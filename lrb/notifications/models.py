from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel


class Notification(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="notifications")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="notifications")
    key = models.CharField(max_length=100)
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=400)
    href = models.CharField(max_length=200, blank=True)
    # A permission codename, never a role: only holders see this notification.
    permission = models.CharField(max_length=100)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "key"], condition=Q(resolved_at__isnull=True), name="uniq_open_notification"
            )
        ]


class NotificationRead(BaseModel):
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="reads")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["notification", "user"], name="uniq_notification_read")]
