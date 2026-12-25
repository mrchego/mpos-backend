import uuid
from decimal import Decimal

import strawberry


@strawberry.input
class CreateCustomerInput:
    name: str
    phone: str
    credit_limit: Decimal


@strawberry.input
class CreditEntryInput:
    customer_id: strawberry.ID
    amount: Decimal
    note: str
    request_id: uuid.UUID
