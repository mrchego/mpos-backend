from django.db import transaction

from lrb.invoicing.models import Invoice, InvoiceLine, InvoiceStatus
from lrb.invoicing.services._common import (
    clean_draft, lock_branch_and_currency, require_invoice, require_status,
)


@transaction.atomic
def update_invoice(*, company_id, branch_id, invoice_id, customer_id, lines: list[dict],
                   due_days: int, note: str) -> Invoice:
    currency = lock_branch_and_currency(company_id=company_id, branch_id=branch_id)
    invoice = require_invoice(invoice_id=invoice_id, company_id=company_id, branch_id=branch_id)
    require_status(invoice, InvoiceStatus.DRAFT, "Only a draft can be edited.")
    fields, rows = clean_draft(company_id=company_id, currency=currency, customer_id=customer_id,
                               lines=lines, due_days=due_days, note=note)
    for name, value in fields.items():
        setattr(invoice, name, value)
    invoice.save(update_fields=[*fields, "updated_at"])
    invoice.lines.all().delete()
    InvoiceLine.objects.bulk_create([InvoiceLine(invoice=invoice, **row) for row in rows])
    return invoice
