from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField
from lrb.sales.models import PaymentMethod


def _user_fk():
    return models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")


class Customer(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="customers")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)  # E.164
    email = models.EmailField(blank=True, default="")
    address = models.CharField(max_length=200, blank=True, default="")
    tax_id = models.CharField(max_length=30, blank=True, default="")
    notes = models.CharField(max_length=500, blank=True, default="")
    credit_limit = MoneyField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [models.UniqueConstraint(fields=["company", "phone"], name="unique_customer_phone")]


class CreditEntry(BaseModel):
    """Append-only. Positive = customer owes more, negative = repayment."""

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="entries")
    amount = MoneyField()
    note = models.CharField(max_length=200)
    method = models.CharField(max_length=10, blank=True, default="")  # how a repayment was paid
    due_date = models.DateField(null=True, blank=True)  # debts only
    created_by = _user_fk()
    request_id = models.UUIDField()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "request_id"], name="unique_credit_request"),
            models.CheckConstraint(condition=~Q(amount=0), name="credit_amount_not_zero"),
        ]


class WalletEntry(BaseModel):
    """Append-only prepaid money. Positive = deposit, negative = used or refunded."""

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="wallet_entries")
    amount = MoneyField()
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, blank=True, default="")
    note = models.CharField(max_length=200)
    created_by = _user_fk()
    request_id = models.UUIDField()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "request_id"], name="unique_wallet_request"),
            models.CheckConstraint(condition=~Q(amount=0), name="wallet_amount_not_zero"),
        ]
