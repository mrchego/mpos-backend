from django.db import transaction

from lrb.invoicing.models import InvoiceStatus
from lrb.invoicing.services._common import require_invoice, require_status


@transaction.atomic
def discard_invoice(*, company_id, branch_id, invoice_id) -> None:
    invoice = require_invoice(invoice_id=invoice_id, company_id=company_id, branch_id=branch_id)
    require_status(invoice, InvoiceStatus.DRAFT, "An issued invoice cannot be deleted. Void it.")
    invoice.delete()
