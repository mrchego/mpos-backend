import uuid

from django.db import transaction
from django.utils import timezone

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.customers.services.reverse_credit import reverse_credit
from lrb.invoicing.amounts import invoice_label
from lrb.invoicing.models import Invoice, InvoiceStatus
from lrb.invoicing.selectors.list_invoice_parts import list_credit_notes
from lrb.invoicing.services._common import (
    lock_branch_and_currency, require_invoice, require_reason, require_status,
)


@transaction.atomic
def void_invoice(*, company_id, branch_id, invoice_id, reason: str, user) -> Invoice:
    lock_branch_and_currency(company_id=company_id, branch_id=branch_id)
    invoice = require_invoice(invoice_id=invoice_id, company_id=company_id, branch_id=branch_id)
    require_status(invoice, InvoiceStatus.ISSUED, "Only an issued invoice can be voided.")
    if list_credit_notes(invoice=invoice).exists():
        raise BusinessRuleViolationError(message="This invoice has credit notes. Credit the rest instead.")

    invoice.void_reason = require_reason(reason)
    invoice.status = InvoiceStatus.VOID
    invoice.voided_by = user
    invoice.voided_at = timezone.now()
    reverse_credit(
        company_id=company_id, user=user, customer_id=invoice.customer_id, amount=invoice.total,
        note=f"Void {invoice_label(invoice.number)}", request_id=uuid.uuid5(invoice.pk, "void"),
    )
    invoice.save(update_fields=["status", "void_reason", "voided_by", "voided_at", "updated_at"])
    return invoice
