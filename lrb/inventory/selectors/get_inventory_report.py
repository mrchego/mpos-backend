"""Opening / purchases / additions / subtractions / usage / closing, per raw material.

One query. Everything is derived from the ledger, so this report can never disagree with
the stock screen - they read the same rows.

    opening + purchases + additions - subtractions - usage = closing

A REVERSAL is counted under the type it undoes (a voided sale takes its quantity back out
of "usage"), which is why every sum below goes through _net().
"""
from decimal import Decimal
from typing import Optional

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import DateRange, to_utc_bounds
from lrb.core.quantity import quantize_quantity
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import MovementType as T
from lrb.inventory.models import RawMaterial

_QTY = DecimalField(max_digits=20, decimal_places=3)
_ZERO = Value(Decimal("0"), output_field=_QTY)

_PURCHASES = (T.PURCHASE,)
_ADDITIONS = (T.ADDITION, T.OPENING, T.TRANSFER_IN)
_SUBTRACTIONS = (T.SUBTRACTION, T.WASTAGE, T.TRANSFER_OUT)
_USAGE = (T.USAGE,)


def _is(types) -> Q:
    values = [t.value for t in types]
    return Q(stock_item__movements__movement_type__in=values) | Q(
        stock_item__movements__movement_type=T.REVERSAL.value,
        stock_item__movements__reverses__movement_type__in=values,
    )


def _net(condition: Q) -> Coalesce:
    return Coalesce(Sum("stock_item__movements__quantity", filter=condition), _ZERO, output_field=_QTY)


def get_inventory_report(
    *, company_id: str, branch_id: str, period: Optional[DateRange] = None
) -> list[dict]:
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    start, end = to_utc_bounds(period, tz=None) if period else (None, None)

    in_range = Q()
    if start:
        in_range &= Q(stock_item__movements__occurred_at__gte=start)
    if end:
        in_range &= Q(stock_item__movements__occurred_at__lt=end)
    after_end = Q(stock_item__movements__occurred_at__gte=end) if end else Q(pk__in=[])

    rows = (
        RawMaterial.objects.select_related("stock_item", "category")
        .filter(company_id=company_id, branch_id=branch_id)
        .annotate(
            r_purchases=_net(in_range & _is(_PURCHASES)),
            r_additions=_net(in_range & _is(_ADDITIONS)),
            r_subtractions=_net(in_range & _is(_SUBTRACTIONS)),
            r_usage=_net(in_range & _is(_USAGE)),
            r_net=_net(in_range),
            r_after=_net(after_end),
        )
        .order_by("name")
    )

    report = []
    for rm in rows:
        item = rm.stock_item
        closing = item.quantity_on_hand - rm.r_after
        report.append(
            {
                "raw_material": rm,
                "opening": quantize_quantity(closing - rm.r_net),
                "purchases": quantize_quantity(rm.r_purchases),
                "additions": quantize_quantity(rm.r_additions),
                "subtractions": quantize_quantity(-rm.r_subtractions),
                "usage": quantize_quantity(-rm.r_usage),
                "closing": quantize_quantity(closing),
                # Valued at the CURRENT average cost: a closing value at a past date's
                # cost would need cost history we do not keep per day.
                "value": quantize_quantity(closing * item.average_cost),
            }
        )
    return report
