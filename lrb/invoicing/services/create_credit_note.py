from django.db import transaction

from lrb.core.clock.core import local_today
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import validate_money_amount
from lrb.customers.services.reverse_credit import reverse_credit
from lrb.invoicing.amounts import credit_note_label, invoice_label
from lrb.invoicing.models import CreditNote, InvoiceStatus
from lrb.invoicing.selectors.get_next_number import get_next_credit_note_number
from lrb.invoicing.selectors.list_invoice_parts import get_credit_note, get_credited_total
from lrb.invoicing.services._common import (
    lock_branch_and_currency, require_invoice, require_reason, require_status,
)


@transaction.atomic
def create_credit_note(*, company_id, branch_id, invoice_id, amount, reason: str, request_id,
                       user) -> CreditNote:
    currency = lock_branch_and_currency(company_id=company_id, branch_id=branch_id)
    invoice = require_invoice(invoice_id=invoice_id, company_id=company_id, branch_id=branch_id)
    previous = get_credit_note(invoice=invoice, request_id=request_id)
    if previous:
        return previous
    require_status(invoice, InvoiceStatus.ISSUED, "Only an issued invoice can be credited.")
    amount = validate_money_amount(amount=amount, currency=currency)
    if amount <= 0:
        raise AppValidationError(message="Enter an amount above zero.", field="amount")
    if amount > invoice.total - get_credited_total(invoice=invoice):
        raise BusinessRuleViolationError(message="That is more than is left on this invoice.")

    note = CreditNote.objects.create(
        invoice=invoice, branch_id=invoice.branch_id, amount=amount, reason=require_reason(reason),
        number=get_next_credit_note_number(branch_id=invoice.branch_id),
        issued_on=local_today(), created_by=user, request_id=request_id,
    )
    reverse_credit(
        company_id=company_id, user=user, customer_id=invoice.customer_id, amount=amount,
        note=f"{credit_note_label(note.number)} for {invoice_label(invoice.number)}", request_id=note.pk,
    )
    return note
