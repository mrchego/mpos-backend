from datetime import datetime
from decimal import Decimal
from typing import Optional

import strawberry

from lrb.inventory.graphql.types import StockAdjustmentKindEnum



@strawberry.input
class CreateRawMaterialInput:
    name: str
    code: str
    unit: str
    category_id: Optional[strawberry.ID] = None
    buying_price: Decimal = Decimal(0)
    reorder_level: Decimal = Decimal(0)
    opening_quantity: Optional[Decimal] = None
    opening_cost: Optional[Decimal] = None
    is_active: bool = True


@strawberry.input
class UpdateRawMaterialInput:
    raw_material_id: strawberry.ID
    name: Optional[str] = None
    code: Optional[str] = None
    unit: Optional[str] = None
    category_id: Optional[strawberry.ID] = None
    clear_category: bool = False
    buying_price: Optional[Decimal] = None
    reorder_level: Optional[Decimal] = None
    is_active: Optional[bool] = None


@strawberry.input
class RawMaterialIdInput:
    raw_material_id: strawberry.ID


@strawberry.input
class CreateRawMaterialCategoryInput:
    name: str
    description: str = ""


@strawberry.input
class UpdateRawMaterialCategoryInput:
    category_id: strawberry.ID
    name: Optional[str] = None
    description: Optional[str] = None


@strawberry.input
class CategoryIdInput:
    category_id: strawberry.ID


@strawberry.input
class AdjustStockInput:
    raw_material_id: strawberry.ID
    kind: StockAdjustmentKindEnum
    quantity: Decimal
    note: str
    unit_cost: Optional[Decimal] = None  # only used when kind = ADD
    occurred_at: Optional[datetime] = None


@strawberry.input
class ReverseMovementInput:
    movement_id: strawberry.ID
    note: str
