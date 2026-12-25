import datetime
from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.type
class CustomerType:
    id: strawberry.ID
    name: str
    phone: str
    email: str
    address: str
    tax_id: str
    notes: str
    is_active: bool
    credit_limit: Decimal
    balance: Decimal
    wallet_balance: Decimal


@strawberry.type
class CustomerPageType:
    items: List[CustomerType]
    total_count: int


@strawberry.type
class ReceivablesSummaryType:
    total_owed: Decimal
    overdue: Decimal
    debtors: int
    wallet_held: Decimal


@strawberry.type
class AgeingType:
    current: Decimal
    days_1_30: Decimal = strawberry.field(name="days1To30")
    days_31_60: Decimal = strawberry.field(name="days31To60")
    days_61_90: Decimal = strawberry.field(name="days61To90")
    days_over_90: Decimal = strawberry.field(name="daysOver90")


@strawberry.type
class StatementRowType:
    id: strawberry.ID
    date: datetime.date
    note: str
    due_date: Optional[datetime.date]
    amount: Decimal
    balance: Decimal


@strawberry.type
class StatementType:
    opening: Decimal
    closing: Decimal
    ageing: AgeingType
    rows: List[StatementRowType]


@strawberry.type
class WalletEntryType:
    id: strawberry.ID
    created_at: datetime.datetime
    note: str
    method: str
    amount: Decimal
