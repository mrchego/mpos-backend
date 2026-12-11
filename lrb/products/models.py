from django.db import models

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField


class Product(BaseModel):
    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="products"
    )
    # Branch scoping: a product belongs to exactly one branch. PROTECT (not CASCADE) so a
    # branch can never take its products with it; branches are deactivated, not deleted.
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="products"
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100)
    price = MoneyField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-name"]
        constraints = [
            # The same SKU may exist in several branches (each keeps its own price/stock),
            # but only once inside a branch.
            models.UniqueConstraint(
                fields=["branch", "sku"], name="unique_product_sku_per_branch"
            )
        ]
        indexes = [models.Index(fields=["branch", "is_active"], name="product_branch_active_idx")]

    def __str__(self):
        return f"{self.name} ({self.sku})"
