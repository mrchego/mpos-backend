from decimal import Decimal

from django.db import transaction

from lrb.core.money.amounts import quantize_money
from lrb.sales.models import LineStatus, Order, Shift


@transaction.atomic
def convert_sales_money(*, company, rate, to_currency) -> int:
    def money(value):
        return quantize_money(value * rate, currency=to_currency)

    count = 0
    for order in Order.objects.select_for_update().filter(company=company):
        settled = order.paid == order.total
        total = Decimal(0)
        for line in order.lines.all():
            line.unit_price = money(line.unit_price)
            line.total = money(line.total)
            line.cogs = (line.cogs * rate).quantize(Decimal("0.000001"))
            line.save(update_fields=["unit_price", "total", "cogs", "updated_at"])
            if line.status != LineStatus.CANCELLED:
                total += line.total
        for payment in order.payments.all():
            payment.amount = money(payment.amount)
            payment.save(update_fields=["amount", "updated_at"])
        order.total = total
        order.paid = total if settled else min(money(order.paid), total)
        order.save(update_fields=["total", "paid", "updated_at"])
        count += 1
    for shift in Shift.objects.select_for_update().filter(company=company):
        for row in shift.amounts.all():
            row.opening = money(row.opening)
            row.expected = None if row.expected is None else money(row.expected)
            row.counted = None if row.counted is None else money(row.counted)
            row.save(update_fields=["opening", "expected", "counted", "updated_at"])
        count += 1
    return count
