from django.db import transaction
from django.utils import timezone

from lrb.core.exceptions import AppValidationError
from lrb.sales.models import LineStatus, Order
from lrb.sales.services._common import lock_open_order

# The only moves allowed, keyed by where the items are now.
NEXT = {
    LineStatus.NEW: LineStatus.PREPARING,
    LineStatus.PREPARING: LineStatus.READY,
    LineStatus.READY: LineStatus.SERVED,
}


@transaction.atomic
def advance_order(*, company_id, branch_id, order_id, from_status: str) -> Order:
    """Move every item of a ticket that is at `from_status` one step on.

    Passing where the items ARE (not where to go) makes a double tap harmless.
    """
    if from_status not in NEXT:
        raise AppValidationError(message="Nothing to move.", field="from_status")
    order = lock_open_order(company_id=company_id, branch_id=branch_id, order_id=order_id)
    order.lines.filter(status=from_status).update(status=NEXT[from_status], updated_at=timezone.now())
    return order
