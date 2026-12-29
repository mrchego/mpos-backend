"""Cache loader. Everything comes from the ledger, so it agrees with the stock screens."""
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import apply_date_range
from lrb.core.clock.zones import get_company_timezone
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import MovementType, RawMaterial, StockItem, StockMovement
from lrb.reports.selectors.require_period import parse_period

TOP_USED = 20
_OUTPUT = DecimalField(max_digits=24, decimal_places=6)


def _value(quantity: str, cost: str) -> Sum:
    return Sum(ExpressionWrapper(F(quantity) * F(cost), output_field=_OUTPUT))


def get_stock_report(*, company_id: str, branch_id: str, start: str, end: str) -> dict:
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    tz = get_company_timezone(company_id=company_id)
    scope = {"company_id": company_id, "branch_id": branch_id}

    # A reversed movement and its reversal cancel out, so both are left out.
    moves = apply_date_range(
        StockMovement.objects.filter(reverses__isnull=True, reversed_by__isnull=True, **scope),
        "occurred_at", date_range=parse_period(start=start, end=end), tz=tz,
    ).order_by()

    by_type = moves.values("movement_type").annotate(value=_value("quantity", "unit_cost"))
    used = (
        moves.filter(movement_type=MovementType.USAGE, stock_item__raw_material__isnull=False)
        .values("stock_item__raw_material__name", "stock_item__unit")
        .annotate(total=Sum("quantity"), value=_value("quantity", "unit_cost"))
        .order_by("value")  # usage is negative, so ascending = biggest cost first
    )[:TOP_USED]
    low = RawMaterial.objects.filter(
        is_active=True, reorder_level__gt=0,
        stock_item__quantity_on_hand__lte=F("reorder_level"), **scope,
    ).select_related("stock_item").order_by("name")
    on_hand = StockItem.objects.filter(**scope).aggregate(
        v=_value("quantity_on_hand", "average_cost"))["v"] or Decimal(0)

    return {
        "value_on_hand": str(on_hand),
        "by_type": [
            {"movement_type": r["movement_type"], "value": str(abs(r["value"]))} for r in by_type
        ],
        "top_used": [
            {"name": r["stock_item__raw_material__name"], "unit": r["stock_item__unit"],
             "quantity": str(-r["total"]), "value": str(-r["value"])}
            for r in used
        ],
        "low_stock": [
            {"name": m.name, "unit": m.stock_item.unit,
             "on_hand": str(m.stock_item.quantity_on_hand), "reorder_level": str(m.reorder_level)}
            for m in low
        ],
    }
