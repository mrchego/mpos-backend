from django.conf import settings
from django.db import models

from lrb.core.models.base import BaseModel


class MessageStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    SENDING = "sending", "Sending"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"


class MessageTemplate(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="message_templates")
    name = models.CharField(max_length=80)
    body = models.CharField(max_length=480)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [models.UniqueConstraint(fields=["company", "name"], name="unique_template_name")]


class Message(BaseModel):
    """One SMS to one number. The body is a snapshot: editing a template never rewrites history."""

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="messages")
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    phone = models.CharField(max_length=20)  # E.164
    body = models.CharField(max_length=640)
    status = models.CharField(max_length=10, choices=MessageStatus.choices, default=MessageStatus.QUEUED)
    provider_id = models.CharField(max_length=100, blank=True, default="")
    error = models.CharField(max_length=200, blank=True, default="")
    batch_id = models.UUIDField()  # same id twice = same send, never a second SMS
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-created_at", "pk"]
        constraints = [models.UniqueConstraint(fields=["batch_id", "phone"], name="unique_message_per_batch")]
        indexes = [models.Index(fields=["company", "-created_at"])]
