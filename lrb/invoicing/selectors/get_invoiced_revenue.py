from decimal import Decimal

from django.db.models import Sum

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import apply_date_range
from lrb.core.tenancy import require_company_id
from lrb.invoicing.models import CreditNote, Invoice, InvoiceStatus


def get_invoiced_revenue(*, company_id, branch_id, date_range=None) -> Decimal:
    """Issued invoices minus credit notes, each counted on its own date. Void ones count for nothing."""
    company_id, branch_id = require_company_id(company_id), require_branch_id(branch_id)
    invoices = apply_date_range(
        Invoice.objects.filter(company_id=company_id, branch_id=branch_id, status=InvoiceStatus.ISSUED),
        "issued_on", date_range=date_range, kind="date",
    )
    notes = apply_date_range(
        CreditNote.objects.filter(invoice__company_id=company_id, branch_id=branch_id),
        "issued_on", date_range=date_range, kind="date",
    )
    billed = invoices.aggregate(s=Sum("total"))["s"] or Decimal(0)
    credited = notes.aggregate(s=Sum("amount"))["s"] or Decimal(0)
    return billed - credited
