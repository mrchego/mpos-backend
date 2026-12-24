from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.purchasing.models import Purchase
from lrb.purchasing.services.pay_purchase import pay_purchase


@transaction.atomic
def pay_supplier(
    *, company_id: str, branch_id: str, supplier_id: str, payments: list[dict], method: str, user
) -> None:
    """Pay several invoices at once. All succeed or none do."""
    ids = [str(p["purchase_id"]) for p in payments]
    if not ids or len(set(ids)) != len(ids):
        raise AppValidationError(message="Choose each invoice once.", field="payments")
    owned = Purchase.objects.filter(
        pk__in=ids, company_id=company_id, branch_id=branch_id, supplier_id=supplier_id
    ).count()
    if owned != len(ids):
        raise AppValidationError(message="An invoice does not belong to this supplier.", field="payments")
    # Fixed lock order, so two people paying at once cannot deadlock.
    for payment in sorted(payments, key=lambda p: str(p["purchase_id"])):
        pay_purchase(
            company_id=company_id, branch_id=branch_id, purchase_id=payment["purchase_id"],
            amount=payment["amount"], method=method, user=user,
        )
