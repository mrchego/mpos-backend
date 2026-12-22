from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.core.models.base import BaseModel
from lrb.core.models.fields import QuantityField, UnitCostField
from lrb.core.units import MAX_UNIT_CODE_LENGTH, UNIT_CHOICES


class StockItemKind(models.TextChoices):
    RAW_MATERIAL = "raw_material", "Raw material"
    PRODUCT = "product", "Product"  # used when stocked products join the ledger


class MovementType(models.TextChoices):
    # in (quantity > 0)
    OPENING = "opening", "Opening stock"
    PURCHASE = "purchase", "Purchase"
    ADDITION = "addition", "Manual addition"
    TRANSFER_IN = "transfer_in", "Transfer in"
    # out (quantity < 0)
    USAGE = "usage", "Usage (sales / production)"
    SUBTRACTION = "subtraction", "Manual subtraction"
    WASTAGE = "wastage", "Wastage"
    TRANSFER_OUT = "transfer_out", "Transfer out"
    # undoes an earlier movement; direction is the opposite of the one it reverses
    REVERSAL = "reversal", "Reversal"


INBOUND_TYPES = frozenset(
    {
        MovementType.OPENING,
        MovementType.PURCHASE,
        MovementType.ADDITION,
        MovementType.TRANSFER_IN,
    }
)
OUTBOUND_TYPES = frozenset(
    {
        MovementType.USAGE,
        MovementType.SUBTRACTION,
        MovementType.WASTAGE,
        MovementType.TRANSFER_OUT,
    }
)


class RawMaterialCategory(BaseModel):
    """Company-wide (like staff), unlike raw materials which belong to one branch."""

    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="raw_material_categories",
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "raw material categories"
        constraints = [
            models.UniqueConstraint(
                Lower("name"), "company", name="unique_rm_category_name_per_company"
            )
        ]

    def __str__(self):
        return self.name


class StockItem(BaseModel):
    """The one thing in the system that HOLDS a quantity, in one branch.

    RawMaterial points at one (today); Product will too (when it is stocked or made from a
    recipe). Everything that moves stock - purchases, usage, wastage, transfers, stock takes -
    talks to StockItem and StockMovement only, so that logic is written once.

    quantity_on_hand / average_cost are a cache of the ledger, kept exact because they are
    changed ONLY by services.post_stock_movement while this row is locked.
    """

    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="stock_items"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="stock_items"
    )
    kind = models.CharField(max_length=20, choices=StockItemKind.choices)
    unit = models.CharField(max_length=MAX_UNIT_CODE_LENGTH, choices=UNIT_CHOICES)
    quantity_on_hand = QuantityField(default=0)
    average_cost = UnitCostField(default=0)  # weighted average, per `unit`

    class Meta:
        indexes = [models.Index(fields=["branch", "kind"], name="stockitem_branch_kind_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(average_cost__gte=0), name="stockitem_average_cost_gte_0"
            )
        ]

    def __str__(self):
        return f"{self.kind} {self.pk} ({self.quantity_on_hand} {self.unit})"


class RawMaterial(BaseModel):
    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="raw_materials"
    )
    # Same rule as Product: one branch each; branches are deactivated, never deleted.
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="raw_materials"
    )
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=100)
    category = models.ForeignKey(
        RawMaterialCategory,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="raw_materials",
    )
    stock_item = models.OneToOneField(
        StockItem, on_delete=models.PROTECT, related_name="raw_material"
    )
    # The price we EXPECT to pay per unit (pre-fills purchases). What stock is actually
    # worth is StockItem.average_cost, which comes from what we really paid.
    buying_price = UnitCostField(default=0)
    reorder_level = QuantityField(default=0)  # 0 = no alert
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "code"], name="unique_raw_material_code_per_branch"
            ),
            models.UniqueConstraint(
                Lower("name"), "branch", name="unique_raw_material_name_per_branch"
            ),
        ]
        indexes = [
            models.Index(fields=["branch", "is_active"], name="rawmaterial_branch_active_idx")
        ]

    @property
    def unit(self) -> str:
        return self.stock_item.unit

    def __str__(self):
        return f"{self.name} ({self.code})"


class StockMovement(BaseModel):
    """The ledger. Append-only: a mistake is fixed by a REVERSAL row, never by an edit.

    quantity is SIGNED (+ in, - out). unit_cost is the cost per unit AT THAT MOMENT, so a
    sale's cost of goods is frozen even when prices change later. quantity_after is the
    running balance, which lets us answer "what was in stock on 5 Nov?" without replaying.
    """

    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="stock_movements"
    )
    branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="stock_movements"
    )
    stock_item = models.ForeignKey(
        StockItem, on_delete=models.PROTECT, related_name="movements"
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = QuantityField()
    unit_cost = UnitCostField()
    quantity_after = QuantityField()
    occurred_at = models.DateTimeField()  # business time; created_at is when it was typed in
    # What caused it, without a GenericForeignKey: ("purchase", <uuid>), ("order", <uuid>) ...
    reference_type = models.CharField(max_length=40, blank=True, default="")
    reference_id = models.UUIDField(null=True, blank=True)
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    reverses = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversed_by",
    )

    class Meta:
        ordering = ["-occurred_at", "-created_at"]
        indexes = [
            models.Index(fields=["stock_item", "occurred_at"], name="stockmove_item_time_idx"),
            models.Index(
                fields=["branch", "movement_type", "occurred_at"],
                name="stockmove_branch_type_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(quantity=0), name="stockmovement_quantity_not_zero"
            ),
            # The sign must match the type. REVERSAL is the one type that may go either way.
            models.CheckConstraint(
                condition=(
                    Q(movement_type__in=sorted(t.value for t in INBOUND_TYPES), quantity__gt=0)
                    | Q(movement_type__in=sorted(t.value for t in OUTBOUND_TYPES), quantity__lt=0)
                    | Q(movement_type=MovementType.REVERSAL.value, reverses__isnull=False)
                ),
                name="stockmovement_sign_matches_type",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise BusinessRuleViolationError(
                message="Stock movements cannot be edited. Post a reversal instead."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise BusinessRuleViolationError(
            message="Stock movements cannot be deleted. Post a reversal instead."
        )

    def __str__(self):
        return f"{self.movement_type} {self.quantity} ({self.stock_item_id})"
