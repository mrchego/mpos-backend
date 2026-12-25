"""Lock order: company currency -> customer row."""
from lrb.core.exceptions import AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.customers.selectors.get_customer import get_customer_for_update
from lrb.sales.models import PaymentMethod


def lock_currency_and_customer(*, company_id, customer_id):
    currency = get_company_currency(company_id=company_id, lock=True).code
    customer = get_customer_for_update(company_id=company_id, customer_id=customer_id)
    if customer is None:
        raise AppValidationError(message="Customer not found.", field="customer_id")
    return currency, customer


def positive_amount(*, amount, currency):
    amount = validate_money_amount(amount=amount, currency=currency)
    if amount <= 0:
        raise AppValidationError(message="Enter an amount above zero.", field="amount")
    return amount


def require_note(note: str) -> str:
    note = (note or "").strip()
    if not note:
        raise AppValidationError(message="Add a short note.", field="note")
    return note[:200]


def require_method(method: str) -> str:
    if method not in PaymentMethod.values:
        raise AppValidationError(message="Choose a payment method.", field="method")
    return method
