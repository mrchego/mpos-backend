from dataclasses import asdict

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.invoicing.graphql import inputs
from lrb.invoicing.graphql.payload import InvoicingPayload
from lrb.invoicing.services.create_credit_note import create_credit_note
from lrb.invoicing.services.create_invoice import create_invoice
from lrb.invoicing.services.discard_invoice import discard_invoice
from lrb.invoicing.services.issue_invoice import issue_invoice
from lrb.invoicing.services.update_invoice import update_invoice
from lrb.invoicing.services.void_invoice import void_invoice


def _run(info, action) -> InvoicingPayload:
    user = get_current_user_or_raise(info)
    branch = get_active_branch(info, user=user)
    ids = {"company_id": str(user.company_id), "branch_id": str(branch.pk)}
    try:
        return InvoicingPayload(success=True, invoice_id=action(user, branch, ids))
    except ApplicationError as e:
        return InvoicingPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class InvoicingMutation:
    @strawberry.mutation
    @require_permission("invoicing.add_invoice")
    def create_sales_invoice(self, info: strawberry.Info,
                             input: inputs.CreateSalesInvoiceInput) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: create_invoice(
            company=user.company, branch=branch, user=user, **asdict(input)).pk)

    @strawberry.mutation
    @require_permission("invoicing.add_invoice")
    def update_sales_invoice(self, info: strawberry.Info,
                             input: inputs.UpdateSalesInvoiceInput) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: update_invoice(**ids, **asdict(input)).pk)

    @strawberry.mutation
    @require_permission("invoicing.add_invoice")
    def discard_sales_invoice(self, info: strawberry.Info, invoice_id: strawberry.ID) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: discard_invoice(invoice_id=invoice_id, **ids))

    # Issuing creates a debt, so it needs the debt permission too.
    @strawberry.mutation
    @require_permission("invoicing.issue_invoice")
    @require_permission("customers.give_credit")
    def issue_sales_invoice(self, info: strawberry.Info, invoice_id: strawberry.ID) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: issue_invoice(
            invoice_id=invoice_id, user=user, **ids).pk)

    @strawberry.mutation
    @require_permission("invoicing.void_invoice")
    def void_sales_invoice(self, info: strawberry.Info,
                           input: inputs.VoidSalesInvoiceInput) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: void_invoice(user=user, **ids, **asdict(input)).pk)

    @strawberry.mutation
    @require_permission("invoicing.add_credit_note")
    def create_credit_note(self, info: strawberry.Info, input: inputs.CreditNoteInput) -> InvoicingPayload:
        return _run(info, lambda user, branch, ids: create_credit_note(
            user=user, **ids, **asdict(input)).invoice_id)
