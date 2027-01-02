from django.db import models

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField
from django.db.models.functions import Lower
from lrb.products.upload_paths import product_image_upload_path

class TaxClass(models.TextChoices):
    STANDARD = "standard", "Standard rated"
    ZERO_RATED = "zero_rated", "Zero rated"
    EXEMPT = "exempt", "Exempt"


class Product(BaseModel):
    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="products"
    )
    # Branch scoping: a product belongs to exactly one branch. PROTECT (not CASCADE) so a
    # branch can never take its products with it; branches are deactivated, not deleted.
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="products"
    )
    category = models.ForeignKey(
        "products.ProductCategory", on_delete=models.PROTECT,
        null=True, blank=True, related_name="products",
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100)
    price = MoneyField()
    barcode = models.CharField(max_length=64, blank=True, default="")
    tax_class = models.CharField(max_length=20, choices=TaxClass.choices, default=TaxClass.STANDARD)
    image = models.ImageField(upload_to=product_image_upload_path, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-name"]
        constraints = [
            # The same SKU may exist in several branches (each keeps its own price/stock),
            # but only once inside a branch.
            models.UniqueConstraint(
                fields=["branch", "sku"], name="unique_product_sku_per_branch"
            ),
            # Optional, so only non-empty barcodes have to be unique.
            models.UniqueConstraint(
                fields=["branch", "barcode"], condition=~models.Q(barcode=""),
                name="unique_product_barcode_per_branch",
            ),
        ]
        indexes = [models.Index(fields=["branch", "is_active"], name="product_branch_active_idx")]

    def __str__(self):
        return f"{self.name} ({self.sku})"

class ProductCategory(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="product_categories")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="product_categories")
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), "branch", name="unique_product_category_per_branch")
        ]

    def __str__(self):
        return self.name
