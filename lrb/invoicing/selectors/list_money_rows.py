from lrb.invoicing.models import CreditNote, Invoice


def list_invoices_for_update(*, company_id):
    return Invoice.objects.select_for_update().filter(company_id=company_id)


def list_credit_notes_for_update(*, company_id):
    return CreditNote.objects.select_for_update().filter(invoice__company_id=company_id)
