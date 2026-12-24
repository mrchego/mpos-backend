from django.conf import settings
from django.db import models
from django.db.models import F, Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField, QuantityField, UnitCostField


class PurchaseKind(models.TextChoices):
    LPO = "lpo", "LPO purchase"
    QUICK = "quick", "Quick market purchase"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    MPESA = "mpesa", "M-Pesa"
    CARD = "card", "Card"
    BANK = "bank", "Bank"


class Supplier(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="suppliers")
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=32, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    location = models.CharField(max_length=255, blank=True, default="")
    tax_identifier = models.CharField(max_length=50, blank=True, default="")  # KRA PIN
    payment_terms = models.CharField(max_length=500, blank=True, default="")
    comments = models.CharField(max_length=1000, blank=True, default="")

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["company", "name"], name="unique_supplier_name")]


class Purchase(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="purchases")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="purchases")
    number = models.PositiveIntegerField()
    kind = models.CharField(max_length=10, choices=PurchaseKind.choices)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, null=True, blank=True, related_name="purchases")
    seller_name = models.CharField(max_length=120, blank=True)  # informal seller
    lpo_number = models.CharField(max_length=60, blank=True)
    total = MoneyField()
    paid = MoneyField(default=0)
    price_flag = models.BooleanField(default=False)
    note = models.CharField(max_length=500, blank=True)
    request_id = models.UUIDField()  # same id twice = same purchase, not a second one
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="unique_purchase_number"),
            models.UniqueConstraint(fields=["company", "request_id"], name="unique_purchase_request"),
            models.CheckConstraint(condition=Q(paid__gte=0) & Q(paid__lte=F("total")), name="purchase_paid_range"),
        ]


class PurchaseLine(BaseModel):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="lines")
    raw_material = models.ForeignKey("inventory.RawMaterial", on_delete=models.PROTECT, related_name="purchase_lines")
    quantity = QuantityField()
    unit_cost = UnitCostField()
    total = MoneyField()


class PurchasePayment(BaseModel):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    amount = MoneyField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
