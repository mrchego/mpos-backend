from django.db import IntegrityError, transaction

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.customers.services._common import lock_currency_and_customer
from lrb.customers.services._details import clean_details


@transaction.atomic
def update_customer(*, company_id, customer_id, name, phone, credit_limit, email="", address="", tax_id="", notes=""):
    _, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    data = clean_details(company_id=company_id, name=name, phone=phone, credit_limit=credit_limit,
                         email=email, address=address, tax_id=tax_id, notes=notes)
    for field, value in data.items():
        setattr(customer, field, value)
    try:
        with transaction.atomic():
            customer.save(update_fields=[*data, "updated_at"])
    except IntegrityError:
        raise BusinessRuleViolationError(message="A customer with this phone number already exists.")
    return customer
