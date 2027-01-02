from django.db.models import Sum

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.core import local_today
from lrb.core.clock.zones import get_company_timezone
from lrb.core.tenancy import require_company_id
from lrb.invoicing.models import CreditNote, Invoice, InvoiceStatus


def get_invoice_stats(*, company_id: str, branch_id: str) -> dict:
    """Cache loader: plain strings in and out."""
    company_id, branch_id = require_company_id(company_id), require_branch_id(branch_id)
    first = local_today(tz=get_company_timezone(company_id=company_id)).replace(day=1)
    invoices = Invoice.objects.filter(company_id=company_id, branch_id=branch_id)
    billed = invoices.filter(status=InvoiceStatus.ISSUED, issued_on__gte=first).aggregate(s=Sum("total"))["s"]
    credited = CreditNote.objects.filter(
        invoice__company_id=company_id, branch_id=branch_id, issued_on__gte=first
    ).aggregate(s=Sum("amount"))["s"]
    return {
        "drafts": invoices.filter(status=InvoiceStatus.DRAFT).count(),
        "billed_this_month": str(billed or 0),
        "credited_this_month": str(credited or 0),
    }
