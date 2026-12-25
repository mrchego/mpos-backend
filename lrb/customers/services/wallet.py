from django.db import transaction

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.customers.models import CreditEntry, WalletEntry
from lrb.customers.selectors.get_credit_entry import get_credit_entry
from lrb.customers.selectors.get_customer_balance import get_customer_balance
from lrb.customers.selectors.get_wallet import get_wallet_balance, get_wallet_entry
from lrb.customers.services._common import (
    lock_currency_and_customer, positive_amount, require_method, require_note,
)


@transaction.atomic
def record_wallet_entry(*, company_id, user, refund: bool, customer_id, amount, note, method, request_id):
    currency, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    previous = get_wallet_entry(customer=customer, request_id=request_id)
    if previous:
        return previous
    amount = positive_amount(amount=amount, currency=currency)
    if refund and amount > get_wallet_balance(customer=customer):
        raise BusinessRuleViolationError(message="The wallet does not have that much.")
    return WalletEntry.objects.create(
        customer=customer, amount=-amount if refund else amount, method=require_method(method),
        note=require_note(note), created_by=user, request_id=request_id,
    )


@transaction.atomic
def pay_debt_from_wallet(*, company_id, user, customer_id, amount, request_id):
    """Both ledgers move together, or neither does."""
    currency, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    previous = get_credit_entry(customer=customer, request_id=request_id)
    if previous:
        return previous
    amount = positive_amount(amount=amount, currency=currency)
    if amount > get_wallet_balance(customer=customer):
        raise BusinessRuleViolationError(message="The wallet does not have that much.")
    if amount > get_customer_balance(customer=customer):
        raise BusinessRuleViolationError(message="That is more than they owe.")
    common = {"customer": customer, "amount": -amount, "created_by": user, "request_id": request_id}
    WalletEntry.objects.create(note="Used to pay debt", **common)
    return CreditEntry.objects.create(note="Paid from wallet", method="wallet", **common)
