from django.db import transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.customers.models import CreditEntry
from lrb.customers.selectors.get_credit_entry import get_credit_entry
from lrb.customers.selectors.get_customer import get_customer_for_update
from lrb.customers.selectors.get_customer_balance import get_customer_balance


@transaction.atomic
def record_credit_entry(*, company_id, customer_id, user, amount, repayment: bool, note: str, request_id):
    currency = get_company_currency(company_id=company_id, lock=True).code
    # The row lock stops two tills from both passing the limit check.
    customer = get_customer_for_update(company_id=company_id, customer_id=customer_id)
    if customer is None:
        raise AppValidationError(message="Customer not found.", field="customer_id")
    previous = get_credit_entry(customer=customer, request_id=request_id)
    if previous:
        return previous
    amount = validate_money_amount(amount=amount, currency=currency)
    if amount <= 0:
        raise AppValidationError(message="Enter an amount above zero.", field="amount")
    balance = get_customer_balance(customer=customer)
    if repayment and amount > balance:
        raise BusinessRuleViolationError(message="That is more than the customer owes.")
    if not repayment and balance + amount > customer.credit_limit:
        raise BusinessRuleViolationError(message="This goes over the credit limit.")
    note = note.strip()[:200]
    if not note:
        raise AppValidationError(message="Add a note.", field="note")
    return CreditEntry.objects.create(
        customer=customer, amount=-amount if repayment else amount,
        note=note, created_by=user, request_id=request_id,
    )
