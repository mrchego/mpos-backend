from django.db import transaction
from django.utils import timezone

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.inventory.models import MovementType, StockItem
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.stocktake.models import StockTakeStatus
from lrb.stocktake.services.require_draft import require_draft


@transaction.atomic
def post_stock_take(*, stock_take_id: str, company_id: str, branch_id: str, user=None):
    """Turn every variance into a ledger movement. All lines post or none do.

    The VARIANCE is applied, not the counted figure: on hand is overwritten by nothing.
    Uncounted items are left alone.
    """
    stock_take = require_draft(stock_take_id=stock_take_id, company_id=company_id, branch_id=branch_id)
    lines = list(
        stock_take.lines.filter(counted_quantity__isnull=False).select_related("material")
    )
    if not lines:
        raise BusinessRuleViolationError(message="Count at least one item before posting.")

    # Lock every row in one fixed order, so this cannot deadlock with sales or transfers.
    items = {
        item.pk: item
        for item in StockItem.objects.select_for_update()
        .filter(pk__in=[line.material.stock_item_id for line in lines])
        .order_by("pk")
    }

    for line in lines:
        variance = line.variance
        line.unit_cost = items[line.material.stock_item_id].average_cost
        if variance:
            try:
                movement = post_stock_movement(
                    company_id=company_id,
                    branch_id=branch_id,
                    stock_item_id=str(line.material.stock_item_id),
                    movement_type=MovementType.ADDITION if variance > 0 else MovementType.SUBTRACTION,
                    quantity=abs(variance),
                    reference_type="stock_take",
                    reference_id=stock_take.pk,
                    note=f"Stock take: {stock_take.note}" if stock_take.note else "Stock take",
                    user=user,
                )
            except BusinessRuleViolationError as e:
                raise BusinessRuleViolationError(
                    message=f"{line.material.name}: {e.message} Count it again."
                )
            line.unit_cost = movement.unit_cost
        line.save(update_fields=["unit_cost", "updated_at"])

    stock_take.status = StockTakeStatus.POSTED
    stock_take.posted_by = user
    stock_take.posted_at = timezone.now()
    stock_take.save(update_fields=["status", "posted_by", "posted_at", "updated_at"])
    return stock_take
