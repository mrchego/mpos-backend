from decimal import Decimal
from typing import List, Optional

import strawberry
import strawberry_django
from strawberry import auto

from lrb.inventory.models import (
    RawMaterial,
    RawMaterialCategory,
    StockMovement,
)
from lrb.inventory.services.adjust_raw_material_stock import StockAdjustmentKind

StockAdjustmentKindEnum = strawberry.enum(StockAdjustmentKind, name="StockAdjustmentKind")


@strawberry_django.type(RawMaterialCategory)
class RawMaterialCategoryType:
    id: auto
    name: auto
    description: auto
    created_at: auto
    updated_at: auto


@strawberry_django.type(RawMaterial)
class RawMaterialType:
    id: auto
    name: auto
    code: auto
    buying_price: auto
    reorder_level: auto
    is_active: auto
    created_at: auto
    updated_at: auto
    category: Optional[RawMaterialCategoryType]

    # The stock figures live on StockItem (the selectors select_related it).
    @strawberry.field
    def unit(self, root: RawMaterial) -> str:
        return root.stock_item.unit

    @strawberry.field
    def quantity_on_hand(self, root: RawMaterial) -> Decimal:
        return root.stock_item.quantity_on_hand

    @strawberry.field
    def average_cost(self, root: RawMaterial) -> Decimal:
        return root.stock_item.average_cost

    @strawberry.field
    def stock_value(self, root: RawMaterial) -> Decimal:
        return (root.stock_item.quantity_on_hand * root.stock_item.average_cost).quantize(
            Decimal("0.001")
        )

    @strawberry.field
    def is_low_stock(self, root: RawMaterial) -> bool:
        return root.reorder_level > 0 and root.stock_item.quantity_on_hand <= root.reorder_level


@strawberry_django.type(StockMovement)
class StockMovementType:
    id: auto
    movement_type: str
    quantity: auto
    unit_cost: auto
    quantity_after: auto
    occurred_at: auto
    reference_type: auto
    reference_id: auto
    note: auto
    created_at: auto

    @strawberry.field
    def unit(self, root: StockMovement) -> str:
        return root.stock_item.unit

        # Which material this row belongs to. A StockItem may later belong to a Product instead,
    # so "no raw material" is a normal answer, not an error.
    @strawberry.field
    def material_id(self, root: StockMovement) -> Optional[strawberry.ID]:
        material = getattr(root.stock_item, "raw_material", None)
        return strawberry.ID(str(material.pk)) if material else None

    @strawberry.field
    def material_name(self, root: StockMovement) -> str:
        material = getattr(root.stock_item, "raw_material", None)
        return material.name if material else ""

    @strawberry.field
    def material_code(self, root: StockMovement) -> str:
        material = getattr(root.stock_item, "raw_material", None)
        return material.code if material else ""

    @strawberry.field
    def is_reversed(self, root: StockMovement) -> bool:
        return getattr(root, "reversed_by", None) is not None


@strawberry.type
class RawMaterialConnection:
    items: List[RawMaterialType]
    total_count: int


@strawberry.type
class RawMaterialCategoryConnection:
    items: List[RawMaterialCategoryType]
    total_count: int


@strawberry.type
class StockMovementConnection:
    items: List[StockMovementType]
    total_count: int


@strawberry.type
class InventoryReportRowType:
    raw_material: RawMaterialType
    opening: Decimal
    purchases: Decimal
    additions: Decimal
    subtractions: Decimal
    usage: Decimal
    closing: Decimal
    value: Decimal


@strawberry.type
class StockSummaryType:
    raw_material_count: int
    low_stock_count: int
    stock_value: Decimal
