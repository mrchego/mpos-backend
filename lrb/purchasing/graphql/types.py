from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class SupplierType:
    id: strawberry.ID
    name: str
    phone: str
    email: str
    location: str
    tax_identifier: str
    payment_terms: str
    comments: str
    balance: Decimal
    created_at: datetime


@strawberry.type
class PurchaseType:
    id: strawberry.ID
    number: int
    kind: str
    seller: str
    total: Decimal
    paid: Decimal
    price_flag: bool
    created_at: datetime


@strawberry.type
class InvoiceType:
    id: strawberry.ID
    number: int
    lpo_number: str
    total: Decimal
    paid: Decimal
    created_at: datetime


@strawberry.type
class SupplierPaymentType:
    id: strawberry.ID
    number: int
    method: str
    amount: Decimal
    created_at: datetime


@strawberry.type
class SupplierDetailType:
    supplier: SupplierType
    invoices: List[InvoiceType]
    payments: List[SupplierPaymentType]


@strawberry.input
class InvoicePaymentInput:
    purchase_id: strawberry.ID
    amount: Decimal


@strawberry.input
class CreateSupplierInput:
    name: str
    phone: str = ""
    email: str = ""
    location: str = ""
    tax_identifier: str = ""
    payment_terms: str = ""
    comments: str = ""


@strawberry.input
class PurchaseLineInput:
    raw_material_id: strawberry.ID
    quantity: Decimal
    total: Decimal


@strawberry.input
class RecordPurchaseInput:
    request_id: UUID
    kind: str
    lines: List[PurchaseLineInput]
    supplier_id: Optional[strawberry.ID] = None
    seller_name: str = ""
    lpo_number: str = ""
    paid: Decimal = Decimal(0)
    method: str = "cash"
    note: str = ""


@strawberry.type
class PurchasingPayload:
    success: bool
    errors: List[MutationError] = strawberry.field(default_factory=list)
