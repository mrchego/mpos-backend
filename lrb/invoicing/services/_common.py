"""Lock order: branch -> company currency -> invoice -> customer row."""
from lrb.branches.models import Branch
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import quantize_money, validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.core.quantity import validate_quantity
from lrb.invoicing.selectors.get_billable_customer import get_billable_customer
from lrb.invoicing.selectors.get_invoice import get_invoice

MAX_LINES = 100


def lock_branch_and_currency(*, company_id, branch_id) -> str:
    # The branch lock serialises numbering and makes the retry checks race-free.
    Branch.objects.select_for_update(no_key=True).get(pk=branch_id, company_id=company_id)
    return get_company_currency(company_id=company_id, lock=True).code


def require_invoice(*, invoice_id, company_id, branch_id):
    invoice = get_invoice(
        invoice_id=invoice_id, company_id=company_id, branch_id=branch_id, for_update=True
    )
    if invoice is None:
        raise AppValidationError(message="Invoice not found.", field="invoice_id")
    return invoice


def require_status(invoice, status, message: str):
    if invoice.status != status:
        raise BusinessRuleViolationError(message=message)


def require_reason(reason: str) -> str:
    reason = (reason or "").strip()
    if not reason:
        raise AppValidationError(message="Say why.", field="reason")
    return reason[:200]


def clean_draft(*, company_id, currency, customer_id, lines: list[dict], due_days: int, note: str):
    """Returns (invoice fields, line rows). The server works out every total."""
    customer = get_billable_customer(company_id=company_id, customer_id=customer_id)
    if customer is None:
        raise AppValidationError(message="Choose an active customer.", field="customer_id")
    if not 0 <= due_days <= 365:
        raise AppValidationError(message="Payment terms are 0 to 365 days.", field="due_days")
    if not 0 < len(lines) <= MAX_LINES:
        raise AppValidationError(message=f"Add 1 to {MAX_LINES} lines.", field="lines")

    rows = []
    for position, line in enumerate(lines):
        description = (line["description"] or "").strip()[:200]
        if not description:
            raise AppValidationError(message="Every line needs a description.", field="lines")
        quantity = validate_quantity(value=line["quantity"], field="lines")
        price = validate_money_amount(amount=line["unit_price"], currency=currency, field="lines")
        total = quantize_money(quantity * price, currency=currency)
        if total <= 0:
            raise AppValidationError(message="Every line must come to more than zero.", field="lines")
        rows.append({"position": position, "description": description,
                     "quantity": quantity, "unit_price": price, "total": total})

    total = validate_money_amount(
        amount=sum(r["total"] for r in rows), currency=currency, field="lines"
    )
    return {"customer": customer, "due_days": due_days,
            "note": (note or "").strip()[:500], "total": total}, rows
