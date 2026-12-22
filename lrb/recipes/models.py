from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import QuantityField


class Recipe(BaseModel):
    """How ONE product is made. A product with a recipe is a "recipe product".

    No money is stored: cost is always worked out from current material costs.
    """

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="recipes")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="recipes")
    product = models.OneToOneField("products.Product", on_delete=models.CASCADE, related_name="recipe")
    yield_quantity = QuantityField(default=1)  # portions one batch makes

    class Meta:
        ordering = ["product__name"]
        constraints = [
            models.CheckConstraint(condition=Q(yield_quantity__gt=0), name="recipe_yield_gt_0")
        ]


class RecipeLine(BaseModel):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="lines")
    # PROTECT: a material used by a recipe cannot be deleted.
    raw_material = models.ForeignKey(
        "inventory.RawMaterial", on_delete=models.PROTECT, related_name="recipe_lines"
    )
    quantity = QuantityField()  # per batch, in the material's base unit

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["recipe", "raw_material"], name="unique_material_per_recipe"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="recipeline_quantity_gt_0"),
        ]
