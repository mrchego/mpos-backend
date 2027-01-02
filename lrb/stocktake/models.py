from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import QuantityField, UnitCostField


class StockTakeStatus(models.TextChoices):
    DRAFT = "draft", "Counting"
    POSTED = "posted", "Posted"
    CANCELLED = "cancelled", "Cancelled"


class StockTake(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="stock_takes")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="stock_takes")
    status = models.CharField(max_length=20, choices=StockTakeStatus.choices, default=StockTakeStatus.DRAFT)
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Two open counts of one branch would correct the same loss twice.
            models.UniqueConstraint(
                fields=["branch"], condition=Q(status="draft"), name="one_draft_stock_take_per_branch"
            )
        ]


class StockTakeLine(BaseModel):
    stock_take = models.ForeignKey(StockTake, on_delete=models.CASCADE, related_name="lines")
    material = models.ForeignKey("inventory.RawMaterial", on_delete=models.PROTECT, related_name="+")
    # All three stay empty until someone counts the item.
    counted_quantity = QuantityField(null=True, blank=True)
    expected_quantity = QuantityField(null=True, blank=True)  # system stock WHEN it was counted
    counted_at = models.DateTimeField(null=True, blank=True)
    unit_cost = UnitCostField(default=0)  # frozen when posted

    class Meta:
        ordering = ["material__name"]
        constraints = [
            models.UniqueConstraint(fields=["stock_take", "material"], name="unique_stock_take_material")
        ]

    @property
    def variance(self):
        if self.counted_quantity is None or self.expected_quantity is None:
            return None
        return self.counted_quantity - self.expected_quantity
