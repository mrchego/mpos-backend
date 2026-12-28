from lrb.accounting.models import CostCenter, ExpenseCategory
from lrb.core.exceptions import AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency


def clean_bill(*, company_id, category, description, amount, cost_center_id) -> dict:
    """Locks the company currency, so call inside a transaction."""
    currency = get_company_currency(company_id=company_id, lock=True).code
    amount = validate_money_amount(amount=amount, currency=currency)
    if amount <= 0:
        raise AppValidationError(message="Enter an amount above zero.", field="amount")
    description = (description or "").strip()
    if not description or len(description) > 200:
        raise AppValidationError(message="Describe it in 1 to 200 characters.", field="description")
    if category not in ExpenseCategory.values:
        raise AppValidationError(message="Choose a category.", field="category")
    center = None
    if cost_center_id:
        center = CostCenter.objects.filter(pk=cost_center_id, company_id=company_id).first()
        if center is None:
            raise AppValidationError(message="Cost centre not found.", field="cost_center_id")
    return {"category": category, "description": description, "amount": amount, "cost_center": center}
