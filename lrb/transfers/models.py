from django.db import models

# Create your models here.
from django.conf import settings
from django.db import models

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import QuantityField, UnitCostField


class StockTransfer(BaseModel):
    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="stock_transfers"
    )
    from_branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="transfers_out"
    )
    to_branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="transfers_in"
    )
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )

    class Meta:
        ordering = ["-created_at"]


class StockTransferLine(BaseModel):
    transfer = models.ForeignKey(StockTransfer, on_delete=models.CASCADE, related_name="lines")
    source_material = models.ForeignKey(
        "inventory.RawMaterial", on_delete=models.PROTECT, related_name="+"
    )
    destination_material = models.ForeignKey(
        "inventory.RawMaterial", on_delete=models.PROTECT, related_name="+"
    )
    quantity = QuantityField()
    unit_cost = UnitCostField()  # frozen at the moment of transfer
