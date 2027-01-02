from datetime import datetime
from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.type
class StockTakeSummaryType:
    id: strawberry.ID
    status: str
    note: str
    created_at: datetime
    line_count: int
    counted_count: int


@strawberry.type
class StockTakePageType:
    items: List[StockTakeSummaryType]
    total_count: int


@strawberry.type
class StockTakeLineType:
    id: strawberry.ID
    name: str
    code: str
    unit: str
    counted_quantity: Optional[Decimal]
    # Null without stocktake.post_stocktake: the person counting should not see the answer.
    expected_quantity: Optional[Decimal]
    variance: Optional[Decimal]
    variance_value: Optional[Decimal]


@strawberry.type
class StockTakeType:
    id: strawberry.ID
    status: str
    note: str
    created_at: datetime
    posted_at: Optional[datetime]
    lines: List[StockTakeLineType]
