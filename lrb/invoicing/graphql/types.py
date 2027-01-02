import datetime
from decimal import Decimal
from typing import List, Optional

import strawberry

# "SalesInvoice...": purchasing already has a GraphQL type called InvoiceType.


@strawberry.type
class SalesInvoiceRowType:
    id: strawberry.ID
    number: str
    status: str
    customer_name: str
    total: Decimal
    credited: Decimal
    issued_on: Optional[datetime.date]
    due_date: Optional[datetime.date]


@strawberry.type
class SalesInvoicePageType:
    items: List[SalesInvoiceRowType]
    total_count: int


@strawberry.type
class SalesInvoiceLineType:
    id: strawberry.ID
    description: str
    quantity: Decimal
    unit_price: Decimal
    total: Decimal


@strawberry.type
class SalesCreditNoteType:
    id: strawberry.ID
    number: str
    amount: Decimal
    reason: str
    issued_on: datetime.date


@strawberry.type
class SalesInvoiceType:
    id: strawberry.ID
    number: str
    status: str
    customer_id: strawberry.ID
    customer_name: str
    customer_phone: str
    customer_address: str
    customer_tax_id: str
    due_days: int
    issued_on: Optional[datetime.date]
    due_date: Optional[datetime.date]
    note: str
    void_reason: str
    total: Decimal
    credited: Decimal
    lines: List[SalesInvoiceLineType]
    credit_notes: List[SalesCreditNoteType]


@strawberry.type
class SalesInvoiceStatsType:
    drafts: int
    billed_this_month: Decimal
    credited_this_month: Decimal


@strawberry.type
class SalesInvoiceCustomerType:
    id: strawberry.ID
    name: str
    phone: str
