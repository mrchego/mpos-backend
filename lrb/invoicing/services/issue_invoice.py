from datetime import timedelta

from django.db import transaction

from lrb.core.clock.core import local_today
from lrb.customers.services.record_credit_entry import record_credit_entry
from lrb.invoicing.amounts import invoice_label
from lrb.invoicing.models import Invoice, InvoiceStatus
from lrb.invoicing.selectors.get_next_number import get_next_invoice_number
from lrb.invoicing.services._common import lock_branch_and_currency, require_invoice, require_status


@transaction.atomic
def issue_invoice(*, company_id, branch_id, invoice_id, user) -> Invoice:
    """Number it and put it on the customer's account. Both happen, or neither."""
    lock_branch_and_currency(company_id=company_id, branch_id=branch_id)
    invoice = require_invoice(invoice_id=invoice_id, company_id=company_id, branch_id=branch_id)
    if invoice.status == InvoiceStatus.ISSUED:
        return invoice  # retry
    require_status(invoice, InvoiceStatus.DRAFT, "This invoice is void.")

    invoice.number = get_next_invoice_number(branch_id=invoice.branch_id)
    invoice.issued_on = local_today()
    invoice.due_date = invoice.issued_on + timedelta(days=invoice.due_days)
    invoice.status = InvoiceStatus.ISSUED
    invoice.issued_by = user
    # Enforces the credit limit and that the customer is still active.
    record_credit_entry(
        company_id=company_id, user=user, repayment=False, customer_id=invoice.customer_id,
        amount=invoice.total, note=f"Invoice {invoice_label(invoice.number)}",
        request_id=invoice.pk, due_date=invoice.due_date,
    )
    invoice.save(update_fields=["number", "issued_on", "due_date", "status", "issued_by", "updated_at"])
    return invoice
