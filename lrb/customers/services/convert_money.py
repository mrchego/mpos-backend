from django.db import transaction

from lrb.core.money.amounts import quantize_money
from lrb.customers.selectors.get_wallet import list_wallet_entries
from lrb.customers.selectors.list_money_rows import list_credit_entries, list_customers_for_update


@transaction.atomic
def convert_customer_money(*, company, rate, to_currency) -> int:
    def money(value):
        return quantize_money(value * rate, currency=to_currency)

    count = 0
    for customer in list_customers_for_update(company_id=company.pk):
        customer.credit_limit = money(customer.credit_limit)
        customer.save(update_fields=["credit_limit", "updated_at"])
        for rows in (list_credit_entries(customer=customer), list_wallet_entries(customer=customer)):
            for entry in rows:
                converted = money(entry.amount)
                if converted:  # a zero would break the not-zero constraint
                    entry.amount = converted
                    entry.save(update_fields=["amount", "updated_at"])
        count += 1
    return count
