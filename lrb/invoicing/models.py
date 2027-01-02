from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField, QuantityField


class InvoiceStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ISSUED = "issued", "Issued"
    VOID = "void", "Void"


def _user_fk(**kwargs):
    return models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", **kwargs)


class Invoice(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="sales_invoices")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="sales_invoices")
    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="sales_invoices")
    number = models.PositiveIntegerField(null=True, blank=True)  # given at issue, so no gaps
    status = models.CharField(max_length=10, choices=InvoiceStatus.choices, default=InvoiceStatus.DRAFT)
    due_days = models.PositiveSmallIntegerField(default=14)
    issued_on = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=500, blank=True, default="")
    total = MoneyField(default=0)
    created_by = _user_fk()
    issued_by = _user_fk(null=True, blank=True)
    voided_by = _user_fk(null=True, blank=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.CharField(max_length=200, blank=True, default="")
    request_id = models.UUIDField()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["branch", "status", "issued_on"], name="invoice_branch_status_idx")]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="unique_invoice_number"),
            models.UniqueConstraint(fields=["company", "request_id"], name="unique_invoice_request"),
        ]


class InvoiceLine(BaseModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    position = models.PositiveSmallIntegerField()
    description = models.CharField(max_length=200)
    quantity = QuantityField()
    unit_price = MoneyField()
    total = MoneyField()

    class Meta:
        ordering = ["position"]


class CreditNote(BaseModel):
    """Append-only: the only way to reduce an issued invoice short of voiding it."""

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="credit_notes")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="+")
    number = models.PositiveIntegerField()
    amount = MoneyField()
    reason = models.CharField(max_length=200)
    issued_on = models.DateField()
    created_by = _user_fk()
    request_id = models.UUIDField()

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="unique_credit_note_number"),
            models.UniqueConstraint(fields=["invoice", "request_id"], name="unique_credit_note_request"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="credit_note_amount_gt_0"),
        ]
