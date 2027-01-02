from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.invoicing.models import Invoice


def get_invoice(*, invoice_id, company_id, branch_id, for_update: bool = False) -> Invoice | None:
    """for_update locks the row. Call that only inside a transaction."""
    qs = Invoice.objects.filter(
        pk=invoice_id,
        company_id=require_company_id(company_id),
        branch_id=require_branch_id(branch_id),
    )
    qs = qs.select_for_update() if for_update else qs.select_related("customer")
    return qs.first()


def get_invoice_by_request(*, company_id, branch_id, request_id) -> Invoice | None:
    return Invoice.objects.filter(
        company_id=require_company_id(company_id),
        branch_id=require_branch_id(branch_id),
        request_id=request_id,
    ).first()
