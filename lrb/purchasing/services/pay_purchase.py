from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.purchasing.models import PaymentMethod, Purchase, PurchasePayment


@transaction.atomic
def pay_purchase(*, company_id: str, branch_id: str, purchase_id: str, amount, method: str, user) -> Purchase:
    currency = get_company_currency(company_id=company_id, lock=True).code
    purchase = (
        Purchase.objects.select_for_update()
        .filter(pk=purchase_id, company_id=company_id, branch_id=branch_id)
        .first()
    )
    if purchase is None:
        raise AppValidationError(message="Purchase not found.", field="purchase")
    amount = validate_money_amount(amount=amount, currency=currency)
    if method not in PaymentMethod.values:
        raise AppValidationError(message="Choose a payment method.", field="method")
    if amount <= 0 or amount > purchase.total - purchase.paid:
        raise AppValidationError(message="Pay more than zero and no more than the balance.", field="amount")
    PurchasePayment.objects.create(purchase=purchase, method=method, amount=amount, created_by=user)
    purchase.paid += amount
    purchase.save(update_fields=["paid", "updated_at"])
    return purchase
