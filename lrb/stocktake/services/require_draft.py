from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.stocktake.models import StockTakeStatus
from lrb.stocktake.selectors.get_stock_take import get_stock_take


def require_draft(*, stock_take_id: str, company_id: str, branch_id: str):
    """Lock the take and confirm it is still open. Call inside a transaction."""
    stock_take = get_stock_take(
        stock_take_id=stock_take_id, company_id=company_id, branch_id=branch_id, for_update=True
    )
    if stock_take is None:
        raise AppValidationError(message="Stock take not found.", field="stock_take_id")
    if stock_take.status != StockTakeStatus.DRAFT:
        raise BusinessRuleViolationError(message="This stock take is already closed.")
    return stock_take
