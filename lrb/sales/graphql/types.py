from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class MenuItemType:
    id: strawberry.ID
    name: str
    price: Decimal
    portions_left: Optional[int]
    barcode: str = ""
    image_url: Optional[str] = None


@strawberry.type
class MenuType:
    currency: str
    decimals: int
    items: List[MenuItemType]


@strawberry.type
class OrderLineType:
    id: strawberry.ID
    name: str
    quantity: int
    unit_price: Decimal
    total: Decimal
    status: str
    note: str


@strawberry.type
class OrderType:
    id: strawberry.ID
    number: int
    kind: str
    label: str
    status: str
    total: Decimal
    paid: Decimal
    waiter: str
    mine: bool
    created_at: datetime
    lines: List[OrderLineType]


@strawberry.type
class ShiftAmountType:
    method: str
    opening: Decimal
    expected: Optional[Decimal]
    counted: Optional[Decimal]


@strawberry.type
class ShiftType:
    id: strawberry.ID
    number: int
    opened_by: str
    opened_at: datetime
    closed_by: Optional[str]
    closed_at: Optional[datetime]
    note: str
    amounts: List[ShiftAmountType]


@strawberry.input
class OrderLineInput:
    product_id: strawberry.ID
    quantity: int
    note: str = ""


@strawberry.input
class CreateOrderInput:
    request_id: UUID
    lines: List[OrderLineInput]
    kind: str = "dine_in"
    label: str = ""
    acting_token: Optional[str] = None


@strawberry.input
class AddOrderLinesInput:
    order_id: strawberry.ID
    request_id: UUID
    lines: List[OrderLineInput]
    acting_token: Optional[str] = None


@strawberry.input
class CancelOrderLineInput:
    line_id: strawberry.ID
    reason: str
    acting_token: Optional[str] = None


@strawberry.input
class TakePaymentInput:
    order_id: strawberry.ID
    request_id: UUID
    method: str
    amount: Decimal
    reference: str = ""
    acting_token: Optional[str] = None


@strawberry.input
class MethodAmountInput:
    method: str
    amount: Decimal


@strawberry.type
class SalesPayload:
    success: bool
    errors: List[MutationError] = strawberry.field(default_factory=list)
    order: Optional[OrderType] = None
