from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.pagination import paginate_queryset
from lrb.invoicing.graphql import types
from lrb.invoicing.graphql.mappers import invoice_type, row_type
from lrb.invoicing.selectors.get_billable_customer import list_billable_customers
from lrb.invoicing.selectors.get_cached_invoice_stats import get_cached_invoice_stats
from lrb.invoicing.selectors.get_invoice import get_invoice
from lrb.invoicing.selectors.list_invoice_parts import list_credit_notes, list_invoice_lines
from lrb.invoicing.selectors.list_invoices import list_invoices


def _scope(info) -> dict:
    user = get_current_user_or_raise(info)
    branch = get_active_branch(info, user=user)
    return {"company_id": str(user.company_id), "branch_id": str(branch.pk)}


@strawberry.type
class InvoicingQuery:
    @strawberry.field
    @require_permission("invoicing.view_invoice")
    def sales_invoice_page(self, info: strawberry.Info, status: str = "", search: str = "",
                           limit: int = 20, offset: int = 0) -> types.SalesInvoicePageType:
        items, total = paginate_queryset(
            list_invoices(**_scope(info), status=status, search=search.strip()),
            limit=limit, offset=offset)
        return types.SalesInvoicePageType(items=[row_type(i) for i in items], total_count=total)

    @strawberry.field
    @require_permission("invoicing.view_invoice")
    def sales_invoice(self, info: strawberry.Info, id: strawberry.ID) -> Optional[types.SalesInvoiceType]:
        found = get_invoice(invoice_id=id, **_scope(info))
        if found is None:
            return None
        return invoice_type(found, lines=list_invoice_lines(invoice=found),
                            notes=list(list_credit_notes(invoice=found)))

    @strawberry.field
    @require_permission("invoicing.view_invoice")
    def sales_invoice_stats(self, info: strawberry.Info) -> types.SalesInvoiceStatsType:
        return types.SalesInvoiceStatsType(**get_cached_invoice_stats(**_scope(info)))

    # Names only, so drafting does not require seeing balances and statements.
    @strawberry.field
    @require_permission("invoicing.add_invoice")
    def sales_invoice_customers(self, info: strawberry.Info,
                                search: str = "") -> List[types.SalesInvoiceCustomerType]:
        user = get_current_user_or_raise(info)
        rows = list_billable_customers(company_id=user.company_id, search=search.strip())[:200]
        return [types.SalesInvoiceCustomerType(id=c.pk, name=c.name, phone=c.phone) for c in rows]
