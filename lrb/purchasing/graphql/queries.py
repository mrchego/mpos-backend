from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.purchasing.graphql.types import (
    InvoiceType,
    PurchaseType,
    SupplierDetailType,
    SupplierPaymentType,
    SupplierType,
)
from lrb.purchasing.models import PurchasePayment
from lrb.purchasing.selectors.purchasing import list_purchases, list_suppliers


def _supplier(s) -> SupplierType:
    return SupplierType(
        id=s.pk, name=s.name, phone=s.phone, email=s.email, location=s.location,
        tax_identifier=s.tax_identifier, payment_terms=s.payment_terms,
        comments=s.comments, balance=s.balance, created_at=s.created_at,
    )


@strawberry.type
class PurchasingQuery:
    @strawberry.field
    @require_permission("purchases.view_purchase")
    def suppliers(self, info: strawberry.Info) -> List[SupplierType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        return [_supplier(s) for s in list_suppliers(company_id=user.company_id, branch_id=branch.pk)]

    @strawberry.field
    @require_permission("purchases.view_purchase")
    def supplier(self, info: strawberry.Info, supplier_id: strawberry.ID) -> Optional[SupplierDetailType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        row = list_suppliers(company_id=user.company_id, branch_id=branch.pk).filter(pk=supplier_id).first()
        if row is None:
            return None
        invoices = list_purchases(company_id=user.company_id, branch_id=branch.pk).filter(supplier=row)
        payments = (
            PurchasePayment.objects.filter(purchase__in=invoices)
            .select_related("purchase")
            .order_by("created_at")
        )
        return SupplierDetailType(
            supplier=_supplier(row),
            invoices=[
                InvoiceType(
                    id=p.pk, number=p.number, lpo_number=p.lpo_number, total=p.total,
                    paid=p.paid, created_at=p.created_at,
                )
                for p in invoices
            ],
            payments=[
                SupplierPaymentType(
                    id=p.pk, number=p.purchase.number, method=p.method, amount=p.amount,
                    created_at=p.created_at,
                )
                for p in payments
            ],
        )

    @strawberry.field
    @require_permission("purchases.view_purchase")
    def purchases(self, info: strawberry.Info, limit: int = 50, offset: int = 0) -> List[PurchaseType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        start, size = max(offset, 0), min(max(limit, 1), 100)
        rows = list_purchases(company_id=user.company_id, branch_id=branch.pk)[start : start + size]
        return [
            PurchaseType(
                id=p.pk, number=p.number, kind=p.kind, total=p.total, paid=p.paid,
                seller=p.supplier.name if p.supplier else p.seller_name,
                price_flag=p.price_flag, created_at=p.created_at,
            )
            for p in rows
        ]
