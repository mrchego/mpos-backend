from dataclasses import asdict
from decimal import Decimal
from typing import List

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import AppPermissionDeniedError, ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.purchasing.graphql.types import (
    CreateSupplierInput,
    InvoicePaymentInput,
    PurchasingPayload,
    RecordPurchaseInput,
)
from lrb.purchasing.services.create_supplier import create_supplier, delete_supplier, update_supplier
from lrb.purchasing.services.pay_supplier import pay_supplier
from lrb.purchasing.services.pay_purchase import pay_purchase
from lrb.purchasing.services.record_purchase import record_purchase


def _run(action) -> PurchasingPayload:
    try:
        action()
        return PurchasingPayload(success=True)
    except ApplicationError as e:
        return PurchasingPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class PurchasingMutation:
    @strawberry.mutation
    @require_permission("purchases.manage_suppliers")
    def create_supplier(
        self, info: strawberry.Info, input: CreateSupplierInput
    ) -> PurchasingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: create_supplier(company=user.company, **asdict(input)))

    @strawberry.mutation
    @require_permission("purchases.manage_suppliers")
    def update_supplier(
        self, info: strawberry.Info, supplier_id: strawberry.ID, input: CreateSupplierInput
    ) -> PurchasingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: update_supplier(company=user.company, supplier_id=supplier_id, **asdict(input)))

    @strawberry.mutation
    @require_permission("purchases.manage_suppliers")
    def delete_supplier(self, info: strawberry.Info, supplier_id: strawberry.ID) -> PurchasingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: delete_supplier(company=user.company, supplier_id=supplier_id))

    @strawberry.mutation
    @require_permission("purchases.pay_supplier")
    def pay_supplier(
        self, info: strawberry.Info, supplier_id: strawberry.ID,
        payments: List[InvoicePaymentInput], method: str,
    ) -> PurchasingPayload:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        return _run(lambda: pay_supplier(
            company_id=user.company_id, branch_id=branch.pk, supplier_id=supplier_id,
            payments=[asdict(p) for p in payments], method=method, user=user,
        ))

    @strawberry.mutation
    def record_purchase(self, info: strawberry.Info, input: RecordPurchaseInput) -> PurchasingPayload:
        # The permission depends on the input, so it is checked here, not by a decorator.
        user = get_current_user_or_raise(info)
        codename = "purchases.add_quick_purchase" if input.kind == "quick" else "purchases.add_purchase"
        if not user_has_permission(user=user, codename=codename):
            raise AppPermissionDeniedError(f"Missing permission: {codename}")
        # Paying a supplier while recording an LPO must not bypass the payment permission.
        if input.kind != "quick" and input.paid and not user_has_permission(
            user=user, codename="purchases.pay_supplier"
        ):
            raise AppPermissionDeniedError("Missing permission: purchases.pay_supplier")
        data = asdict(input)
        return _run(lambda: record_purchase(
            company=user.company, branch=get_active_branch(info, user=user), user=user, **data
        ))

    @strawberry.mutation
    @require_permission("purchases.pay_supplier")
    def pay_purchase(
        self, info: strawberry.Info, purchase_id: strawberry.ID, amount: Decimal, method: str
    ) -> PurchasingPayload:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        return _run(lambda: pay_purchase(
            company_id=user.company_id, branch_id=branch.pk, purchase_id=purchase_id,
            amount=amount, method=method, user=user,
        ))
