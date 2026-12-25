from django.db import transaction

from lrb.core.clock.core import local_today
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.customers.models import CreditEntry
from lrb.customers.selectors.get_credit_entry import get_credit_entry
from lrb.customers.selectors.get_customer_balance import get_customer_balance
from lrb.customers.services._common import (
    lock_currency_and_customer, positive_amount, require_method, require_note,
)


@transaction.atomic
def record_credit_entry(
    *, company_id, user, repayment: bool, customer_id, amount, note, request_id, due_date=None, method: str = "",
) -> CreditEntry:
    currency, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    previous = get_credit_entry(customer=customer, request_id=request_id)
    if previous:
        return previous  # a retry, not a second entry
    amount = positive_amount(amount=amount, currency=currency)
    note = require_note(note)
    balance = get_customer_balance(customer=customer)
    if repayment:
        method, due_date = require_method(method), None
        if amount > balance:
            raise BusinessRuleViolationError(message="That is more than they owe. Put the extra in the wallet.")
        amount = -amount
    else:
        method = ""
        if not customer.is_active:
            raise BusinessRuleViolationError(message="This customer is switched off.")
        if balance + amount > customer.credit_limit:
            raise BusinessRuleViolationError(message="This goes over their credit limit.")
        due_date = due_date or local_today()
        if due_date < local_today():
            raise AppValidationError(message="The due date cannot be in the past.", field="due_date")
    return CreditEntry.objects.create(
        customer=customer, amount=amount, note=note, method=method, due_date=due_date,
        created_by=user, request_id=request_id,
    )
