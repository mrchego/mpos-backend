import datetime
from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.type
class CostCenterType:
    id: strawberry.ID
    name: str


@strawberry.type
class ExpenseType:
    id: strawberry.ID
    category: str
    description: str
    amount: Decimal
    method: str
    spent_on: datetime.date
    cost_center: Optional[str]
    from_till: bool
    voided: bool


@strawberry.type
class ExpensePageType:
    items: List[ExpenseType]
    total_count: int


@strawberry.type
class RecurringType:
    id: strawberry.ID
    description: str
    amount: Decimal
    next_due: datetime.date


@strawberry.type
class CategoryTotalType:
    category: str
    total: Decimal


@strawberry.type
class ProfitLossType:
    revenue: Decimal
    cogs: Decimal
    wastage: Decimal
    gross_profit: Decimal
    expenses: Decimal
    net_profit: Decimal
    by_category: List[CategoryTotalType]
