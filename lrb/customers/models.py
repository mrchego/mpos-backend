from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField


class Customer(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="customers")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    credit_limit = MoneyField(default=0)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [models.UniqueConstraint(fields=["company", "phone"], name="unique_customer_phone")]


class CreditEntry(BaseModel):
    """Append-only. Positive = customer owes more, negative = repayment."""

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="entries")
    amount = MoneyField()
    note = models.CharField(max_length=200)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    request_id = models.UUIDField()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "request_id"], name="unique_credit_request"),
            models.CheckConstraint(condition=~Q(amount=0), name="credit_amount_not_zero"),
        ]
