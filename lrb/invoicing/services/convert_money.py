from django.db import transaction

from lrb.core.money.amounts import quantize_money
from lrb.invoicing.selectors.list_invoice_parts import list_invoice_lines
from lrb.invoicing.selectors.list_money_rows import list_credit_notes_for_update, list_invoices_for_update


@transaction.atomic
def convert_invoicing_money(*, company, rate, to_currency) -> int:
    def money(value):
        return quantize_money(value * rate, currency=to_currency)

    count = 0
    for invoice in list_invoices_for_update(company_id=company.pk):
        total = 0
        for line in list_invoice_lines(invoice=invoice):
            line.unit_price, line.total = money(line.unit_price), money(line.total)
            line.save(update_fields=["unit_price", "total", "updated_at"])
            total += line.total
        invoice.total = total  # still equals the sum of its lines after rounding
        invoice.save(update_fields=["total", "updated_at"])
        count += 1
    for note in list_credit_notes_for_update(company_id=company.pk):
        converted = money(note.amount)
        if converted:  # zero would break the constraint
            note.amount = converted
            note.save(update_fields=["amount", "updated_at"])
    return count
