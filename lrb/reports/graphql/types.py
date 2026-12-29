from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.type
class SalesRowType:
    label: str
    quantity: int
    orders: int
    revenue: Decimal
    cogs: Optional[Decimal]          # null without reports.view_margins
    gross_profit: Optional[Decimal]  # null without reports.view_margins


@strawberry.type
class PaymentTotalType:
    method: str
    total: Decimal


@strawberry.type
class SalesReportType:
    totals: SalesRowType
    by_day: List[SalesRowType]
    by_hour: List[SalesRowType]
    by_product: List[SalesRowType]
    by_staff: List[SalesRowType]
    by_kind: List[SalesRowType]
    payments: List[PaymentTotalType]


@strawberry.type
class MovementValueType:
    movement_type: str
    value: Decimal


@strawberry.type
class UsedMaterialType:
    name: str
    unit: str
    quantity: Decimal
    value: Decimal


@strawberry.type
class LowStockType:
    name: str
    unit: str
    on_hand: Decimal
    reorder_level: Decimal


@strawberry.type
class StockReportType:
    value_on_hand: Decimal
    by_type: List[MovementValueType]
    top_used: List[UsedMaterialType]
    low_stock: List[LowStockType]
