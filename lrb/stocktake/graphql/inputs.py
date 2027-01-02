from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.input
class StartStockTakeInput:
    note: str = ""


@strawberry.input
class StockCountInput:
    line_id: strawberry.ID
    counted_quantity: Optional[Decimal] = None


@strawberry.input
class SaveStockCountsInput:
    stock_take_id: strawberry.ID
    counts: List[StockCountInput]


@strawberry.input
class StockTakeIdInput:
    stock_take_id: strawberry.ID
