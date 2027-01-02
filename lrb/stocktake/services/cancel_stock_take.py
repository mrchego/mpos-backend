from django.db import transaction

from lrb.stocktake.models import StockTakeStatus
from lrb.stocktake.services.require_draft import require_draft


@transaction.atomic
def cancel_stock_take(*, stock_take_id: str, company_id: str, branch_id: str):
    stock_take = require_draft(stock_take_id=stock_take_id, company_id=company_id, branch_id=branch_id)
    stock_take.status = StockTakeStatus.CANCELLED
    stock_take.save(update_fields=["status", "updated_at"])
    return stock_take
