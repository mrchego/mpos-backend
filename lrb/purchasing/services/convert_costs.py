from decimal import Decimal

from django.db import transaction

from lrb.core.money.amounts import quantize_money
from lrb.purchasing.models import Purchase


@transaction.atomic
def convert_purchase_money(*, company, rate, to_currency) -> int:
    def money(value):
        return quantize_money(value * rate, currency=to_currency)

    count = 0
    for purchase in Purchase.objects.select_for_update().filter(company=company):
        settled = purchase.paid == purchase.total
        total = Decimal(0)
        for line in purchase.lines.all():
            line.total = money(line.total)
            line.unit_cost = (line.unit_cost * rate).quantize(Decimal("0.000001"))
            line.save(update_fields=["total", "unit_cost", "updated_at"])
            total += line.total
        for payment in purchase.payments.all():
            payment.amount = money(payment.amount)
            payment.save(update_fields=["amount", "updated_at"])
        purchase.total = total
        purchase.paid = total if settled else min(money(purchase.paid), total)
        purchase.save(update_fields=["total", "paid", "updated_at"])
        count += 1
    return count
