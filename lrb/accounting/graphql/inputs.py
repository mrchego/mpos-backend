import datetime
import uuid
from decimal import Decimal
from typing import Optional

import strawberry


@strawberry.input
class ExpenseInput:
    category: str
    description: str
    amount: Decimal
    method: str
    request_id: uuid.UUID
    from_till: bool = False
    spent_on: Optional[datetime.date] = None
    cost_center_id: Optional[strawberry.ID] = None


@strawberry.input
class RecurringInput:
    category: str
    description: str
    amount: Decimal
    next_due: datetime.date
    cost_center_id: Optional[strawberry.ID] = None


@strawberry.input
class PayRecurringInput:
    recurring_id: strawberry.ID
    method: str
    due_on: datetime.date
    request_id: uuid.UUID
