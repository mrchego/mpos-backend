from django.db import transaction

from lrb.core.money.amounts import quantize_money
from lrb.customers.selectors.list_money_rows import list_credit_entries, list_customers_for_update


@transaction.atomic
def convert_customer_money(*, company, rate, to_currency) -> int:
    count = 0
    for customer in list_customers_for_update(company_id=company.pk):
        customer.credit_limit = quantize_money(customer.credit_limit * rate, currency=to_currency)
        customer.save(update_fields=["credit_limit", "updated_at"])
        for entry in list_credit_entries(customer=customer):
            entry.amount = quantize_money(entry.amount * rate, currency=to_currency)
            entry.save(update_fields=["amount", "updated_at"])
        count += 1
    return count
