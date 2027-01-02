from django.db import transaction

from lrb.customers.models import CreditEntry, WalletEntry
from lrb.customers.selectors.get_credit_entry import get_credit_entry
from lrb.customers.selectors.get_customer_balance import get_customer_balance
from lrb.customers.selectors.get_wallet import get_wallet_entry
from lrb.customers.services._common import lock_currency_and_customer, require_note
from lrb.invoicing.amounts import split_credit


@transaction.atomic
def reverse_credit(*, company_id, user, customer_id, amount, note: str, request_id) -> None:
    """Give a customer back `amount`: off their debt first, the rest into their wallet.

    `amount` is already validated by the caller. The customers app owns these ledgers,
    so invoicing asks here instead of writing rows itself.
    """
    _, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    if get_credit_entry(customer=customer, request_id=request_id) or get_wallet_entry(
        customer=customer, request_id=request_id
    ):
        return
    off_debt, to_wallet = split_credit(amount=amount, balance=get_customer_balance(customer=customer))
    common = {"customer": customer, "note": require_note(note), "created_by": user, "request_id": request_id}
    if off_debt:
        CreditEntry.objects.create(amount=-off_debt, method="adjust", **common)
    if to_wallet:
        WalletEntry.objects.create(amount=to_wallet, **common)
