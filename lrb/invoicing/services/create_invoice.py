from django.db import transaction

from lrb.invoicing.models import Invoice, InvoiceLine
from lrb.invoicing.selectors.get_invoice import get_invoice_by_request
from lrb.invoicing.services._common import clean_draft, lock_branch_and_currency


@transaction.atomic
def create_invoice(*, company, branch, user, customer_id, lines: list[dict], due_days: int,
                   note: str, request_id) -> Invoice:
    currency = lock_branch_and_currency(company_id=company.pk, branch_id=branch.pk)
    previous = get_invoice_by_request(company_id=company.pk, branch_id=branch.pk, request_id=request_id)
    if previous:
        return previous  # a retry, not a second invoice
    fields, rows = clean_draft(company_id=company.pk, currency=currency, customer_id=customer_id,
                               lines=lines, due_days=due_days, note=note)
    invoice = Invoice.objects.create(
        company=company, branch=branch, created_by=user, request_id=request_id, **fields
    )
    InvoiceLine.objects.bulk_create([InvoiceLine(invoice=invoice, **row) for row in rows])
    return invoice
