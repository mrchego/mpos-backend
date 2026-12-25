from django.db import IntegrityError, transaction

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.customers.models import Customer
from lrb.customers.services._details import clean_details


@transaction.atomic
def create_customer(*, company, name, phone, credit_limit, email="", address="", tax_id="", notes="") -> Customer:
    data = clean_details(company_id=company.pk, name=name, phone=phone, credit_limit=credit_limit,
                         email=email, address=address, tax_id=tax_id, notes=notes)
    try:
        with transaction.atomic():
            return Customer.objects.create(company=company, **data)
    except IntegrityError:
        raise BusinessRuleViolationError(message="A customer with this phone number already exists.")
