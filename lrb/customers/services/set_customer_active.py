from django.db import transaction

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.customers.selectors.get_customer_balance import get_customer_balance
from lrb.customers.selectors.get_wallet import get_wallet_balance
from lrb.customers.services._common import lock_currency_and_customer


@transaction.atomic
def set_customer_active(*, company_id, customer_id, is_active: bool):
    _, customer = lock_currency_and_customer(company_id=company_id, customer_id=customer_id)
    if not is_active and (get_customer_balance(customer=customer) or get_wallet_balance(customer=customer)):
        raise BusinessRuleViolationError(message="Clear their debt and wallet first.")
    customer.is_active = is_active
    customer.save(update_fields=["is_active", "updated_at"])
    return customer
