"""Cache loader: strings in, JSON-safe values out."""
from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import ExtractHour, TruncDate

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import apply_date_range
from lrb.core.clock.zones import get_company_timezone
from lrb.core.tenancy import require_company_id
from lrb.reports.selectors.require_period import parse_period
from lrb.sales.models import LineStatus, OrderLine, OrderStatus, Payment

TOP_PRODUCTS = 50
ZERO = Decimal(0)


def _money(row: dict) -> dict:
    revenue, cogs = row["revenue"] or ZERO, row["cogs"] or ZERO
    return {"revenue": str(revenue), "cogs": str(cogs), "gross_profit": str(revenue - cogs)}


def get_sales_report(*, company_id: str, branch_id: str, start: str, end: str) -> dict:
    company_id = require_company_id(company_id)
    branch_id = require_branch_id(branch_id)
    tz = get_company_timezone(company_id=company_id)
    period = parse_period(start=start, end=end)

    # Same definition of "a sale" as the profit and loss: paid orders, minus cancelled lines.
    lines = apply_date_range(
        OrderLine.objects.filter(
            order__company_id=company_id,
            order__branch_id=branch_id,
            order__status=OrderStatus.PAID,
        ).exclude(status=LineStatus.CANCELLED),
        "order__created_at", date_range=period, tz=tz,
    ).order_by()  # the default ordering would break the GROUP BY below

    sums = {"revenue": Sum("total"), "cogs": Sum("cogs"), "quantity": Sum("quantity"),
            "orders": Count("order", distinct=True)}

    def grouped(*keys, **expressions):
        return lines.values(*keys, **expressions).annotate(**sums)

    def row(label, r) -> dict:
        return {"label": label, "quantity": r["quantity"] or 0, "orders": r["orders"], **_money(r)}

    totals = lines.aggregate(**sums)
    by_day = grouped(day=TruncDate("order__created_at", tzinfo=tz)).order_by("day")
    by_hour = grouped(hour=ExtractHour("order__created_at", tzinfo=tz)).order_by("hour")
    by_product = grouped("product_id", "product__name").order_by("-revenue")[:TOP_PRODUCTS]
    by_staff = grouped("order__served_by_id", "order__served_by__email").order_by("-revenue")
    by_kind = grouped("order__kind").order_by("-revenue")

    payments = apply_date_range(
        Payment.objects.filter(company_id=company_id, branch_id=branch_id),
        "created_at", date_range=period, tz=tz,
    ).values("method").annotate(total=Sum("amount")).order_by("-total")

    return {
        "totals": row("Total", totals),
        "by_day": [row(r["day"].isoformat(), r) for r in by_day],
        "by_hour": [row(f"{r['hour']:02d}:00", r) for r in by_hour],
        "by_product": [row(r["product__name"], r) for r in by_product],
        "by_staff": [row(r["order__served_by__email"], r) for r in by_staff],
        "by_kind": [row(r["order__kind"], r) for r in by_kind],
        "payments": [{"method": r["method"], "total": str(r["total"])} for r in payments],
    }
