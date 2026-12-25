from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.customers.models import Customer
from lrb.customers.selectors.get_customer_by_phone import get_customer_by_phone


@transaction.atomic
def create_customer(*, company, name: str, phone: str, credit_limit) -> Customer:
    currency = get_company_currency(company_id=company.pk, lock=True).code
    name, phone = name.strip(), phone.replace(" ", "")
    if not name or not phone:
        raise AppValidationError(message="Name and phone are required.", field="name")
    limit = validate_money_amount(amount=credit_limit, currency=currency)
    if limit < 0:
        raise AppValidationError(message="Limit cannot be negative.", field="credit_limit")
    duplicate = BusinessRuleViolationError(message="That phone number is already registered.")
    if get_customer_by_phone(company_id=company.pk, phone=phone):
        raise duplicate
    try:
        with transaction.atomic():
            return Customer.objects.create(company=company, name=name, phone=phone, credit_limit=limit)
    except IntegrityError:
        raise duplicate
