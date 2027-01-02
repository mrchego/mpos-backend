from decimal import Decimal

from django.db.models import Sum

from lrb.invoicing.models import CreditNote, Invoice


def list_invoice_lines(*, invoice: Invoice):
    return invoice.lines.all()


def list_credit_notes(*, invoice: Invoice):
    return invoice.credit_notes.all()


def get_credited_total(*, invoice: Invoice) -> Decimal:
    return invoice.credit_notes.aggregate(s=Sum("amount"))["s"] or Decimal(0)


def get_credit_note(*, invoice: Invoice, request_id) -> CreditNote | None:
    return invoice.credit_notes.filter(request_id=request_id).first()
