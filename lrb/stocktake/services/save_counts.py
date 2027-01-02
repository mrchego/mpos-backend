from django.db import transaction
from django.utils import timezone

from lrb.core.exceptions import AppValidationError
from lrb.core.quantity import validate_quantity
from lrb.inventory.models import StockItem
from lrb.stocktake.services.require_draft import require_draft


@transaction.atomic
def save_counts(*, stock_take_id: str, company_id: str, branch_id: str, counts: list):
    """`counts` is a list of (line_id, counted or None). None clears a count.

    The system quantity is captured at the moment of counting, so sales made between
    counting and posting are not mistaken for losses.
    """
    stock_take = require_draft(stock_take_id=stock_take_id, company_id=company_id, branch_id=branch_id)
    lines = {str(line.pk): line for line in stock_take.lines.select_related("material")}

    ids = [str(line_id) for line_id, _ in counts]
    if len(ids) != len(set(ids)) or not set(ids) <= set(lines):
        raise AppValidationError(message="Refresh the page and try again.", field="counts")

    item_ids = [lines[i].material.stock_item_id for i in ids]
    on_hand = dict(
        StockItem.objects.select_for_update()
        .filter(pk__in=item_ids)
        .order_by("pk")
        .values_list("pk", "quantity_on_hand")
    )

    now = timezone.now()
    for line_id, counted in counts:
        line = lines[str(line_id)]
        if counted is None:
            line.counted_quantity = line.expected_quantity = line.counted_at = None
        else:
            line.counted_quantity = validate_quantity(value=counted, allow_zero=True)
            line.expected_quantity = on_hand[line.material.stock_item_id]
            line.counted_at = now
        line.save(update_fields=["counted_quantity", "expected_quantity", "counted_at", "updated_at"])
    return stock_take
