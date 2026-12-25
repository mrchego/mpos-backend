from django.conf import settings
from django.db import models
from django.db.models import F, Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField, UnitCostField


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    MPESA = "mpesa", "M-Pesa"
    CARD = "card", "Card"
    CHEQUE = "cheque", "Cheque"


class OrderKind(models.TextChoices):
    DINE_IN = "dine_in", "Dine in"
    TAKE_AWAY = "take_away", "Take away"
    DELIVERY = "delivery", "Delivery"


class OrderStatus(models.TextChoices):
    OPEN = "open", "Open"
    PAID = "paid", "Paid"
    CANCELLED = "cancelled", "Cancelled"


class LineStatus(models.TextChoices):
    NEW = "new", "New"
    PREPARING = "preparing", "Preparing"
    READY = "ready", "Ready"
    SERVED = "served", "Served"
    CANCELLED = "cancelled", "Cancelled"


def _user_fk(**kwargs):
    return models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", **kwargs)


class Shift(BaseModel):
    """One open shift per branch: the period the till's money is counted over."""

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="shifts")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="shifts")
    number = models.PositiveIntegerField()
    opened_by = _user_fk()
    opened_at = models.DateTimeField()
    closed_by = _user_fk(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ["-opened_at"]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="unique_shift_number"),
            models.UniqueConstraint(fields=["branch"], condition=Q(closed_at__isnull=True), name="one_open_shift_per_branch"),
        ]


class ShiftAmount(BaseModel):
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="amounts")
    method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    opening = MoneyField(default=0)
    expected = MoneyField(null=True, blank=True)  # frozen at close
    counted = MoneyField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["shift", "method"], name="unique_shift_method")]


class Order(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="orders")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="orders")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="orders")
    number = models.PositiveIntegerField()
    kind = models.CharField(max_length=12, choices=OrderKind.choices, default=OrderKind.DINE_IN)
    label = models.CharField(max_length=80, blank=True, default="")  # table or customer name
    status = models.CharField(max_length=12, choices=OrderStatus.choices, default=OrderStatus.OPEN)
    total = MoneyField(default=0)
    paid = MoneyField(default=0)
    served_by = _user_fk()   # who gets the credit
    created_by = _user_fk()  # who was signed in on the device
    request_id = models.UUIDField()  # same id twice = same order, not a second one

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["branch", "status", "created_at"], name="order_branch_status_idx")]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="unique_order_number"),
            models.UniqueConstraint(fields=["company", "request_id"], name="unique_order_request"),
            models.CheckConstraint(condition=Q(paid__gte=0) & Q(paid__lte=F("total")), name="order_paid_range"),
        ]


class OrderLine(BaseModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="order_lines")
    name = models.CharField(max_length=255)  # snapshot: renaming a product never rewrites a receipt
    unit_price = MoneyField()                # snapshot
    quantity = models.PositiveIntegerField()
    total = MoneyField()
    cogs = UnitCostField(default=0)          # what the ingredients cost at the moment of sale
    status = models.CharField(max_length=12, choices=LineStatus.choices, default=LineStatus.NEW)
    note = models.CharField(max_length=200, blank=True, default="")
    batch_id = models.UUIDField()            # retry key for one "send to kitchen"
    cancelled_by = _user_fk(null=True, blank=True)
    cancel_reason = models.CharField(max_length=200, blank=True, default="")
    wasted = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [models.Index(fields=["order", "status"], name="orderline_order_status_idx")]


class Payment(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="order_payments")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="order_payments")
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="payments")
    method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    amount = MoneyField()
    reference = models.CharField(max_length=40, blank=True, default="")
    received_by = _user_fk()
    request_id = models.UUIDField()

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["company", "request_id"], name="unique_payment_request"),
            # One M-Pesa message can't pay two bills.
            models.UniqueConstraint(
                fields=["company", "reference"],
                condition=Q(method="mpesa") & ~Q(reference=""),
                name="unique_mpesa_reference",
            ),
            models.CheckConstraint(condition=Q(amount__gt=0), name="payment_amount_gt_0"),
        ]
