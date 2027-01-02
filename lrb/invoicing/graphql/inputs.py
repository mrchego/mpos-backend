import uuid
from decimal import Decimal
from typing import List

import strawberry


@strawberry.input
class SalesInvoiceLineInput:
    description: str
    quantity: Decimal
    unit_price: Decimal


@strawberry.input
class CreateSalesInvoiceInput:
    customer_id: strawberry.ID
    lines: List[SalesInvoiceLineInput]
    request_id: uuid.UUID
    due_days: int = 14
    note: str = ""


@strawberry.input
class UpdateSalesInvoiceInput:
    invoice_id: strawberry.ID
    customer_id: strawberry.ID
    lines: List[SalesInvoiceLineInput]
    due_days: int = 14
    note: str = ""


@strawberry.input
class VoidSalesInvoiceInput:
    invoice_id: strawberry.ID
    reason: str


@strawberry.input
class CreditNoteInput:
    invoice_id: strawberry.ID
    amount: Decimal
    reason: str
    request_id: uuid.UUID
