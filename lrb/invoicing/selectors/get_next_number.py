from django.db.models import Max

from lrb.invoicing.models import CreditNote, Invoice


def get_next_invoice_number(*, branch_id) -> int:
    """Call only while holding the branch lock."""
    return (Invoice.objects.filter(branch_id=branch_id).aggregate(n=Max("number"))["n"] or 0) + 1


def get_next_credit_note_number(*, branch_id) -> int:
    return (CreditNote.objects.filter(branch_id=branch_id).aggregate(n=Max("number"))["n"] or 0) + 1
