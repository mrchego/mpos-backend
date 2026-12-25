import datetime
import uuid
from decimal import Decimal
from typing import Optional

import strawberry


@strawberry.input
class CreateCustomerInput:
    name: str
    phone: str
    credit_limit: Decimal
    email: str = ""
    address: str = ""
    tax_id: str = ""
    notes: str = ""


@strawberry.input
class UpdateCustomerInput(CreateCustomerInput):
    customer_id: strawberry.ID


@strawberry.input
class CreditEntryInput:
    customer_id: strawberry.ID
    amount: Decimal
    note: str
    request_id: uuid.UUID
    due_date: Optional[datetime.date] = None
    method: str = ""


@strawberry.input
class WalletEntryInput:
    customer_id: strawberry.ID
    amount: Decimal
    note: str
    method: str
    request_id: uuid.UUID


@strawberry.input
class PayFromWalletInput:
    customer_id: strawberry.ID
    amount: Decimal
    request_id: uuid.UUID
