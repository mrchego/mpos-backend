from django.db import transaction

from lrb.accounting.models import Expense, RecurringExpense
from lrb.core.money.amounts import quantize_money


@transaction.atomic
def convert_accounting_money(*, company, rate, to_currency) -> int:
    count = 0
    for model in (Expense, RecurringExpense):
        for row in model.objects.select_for_update().filter(company=company):
            converted = quantize_money(row.amount * rate, currency=to_currency)
            if converted:
                row.amount = converted
                row.save(update_fields=["amount", "updated_at"])
                count += 1
    return count
