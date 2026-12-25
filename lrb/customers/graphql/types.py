from decimal import Decimal

import strawberry


@strawberry.type
class CustomerType:
    id: strawberry.ID
    name: str
    phone: str
    credit_limit: Decimal
    balance: Decimal
