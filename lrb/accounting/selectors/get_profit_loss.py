from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum

from lrb.accounting.selectors.list_expenses import list_expenses
from lrb.core.clock.ranges import apply_date_range
from lrb.inventory.models import MovementType, StockMovement
from lrb.invoicing.selectors.get_invoiced_revenue import get_invoiced_revenue
from lrb.sales.models import LineStatus, OrderLine, OrderStatus


def get_profit_loss(*, company_id, branch_id, date_range=None) -> dict:
    zero = Decimal(0)
    expenses = list_expenses(
        company_id=company_id, branch_id=branch_id, date_range=date_range
    )
    lines = apply_date_range(
        OrderLine.objects.filter(
            order__company_id=company_id, order__branch_id=branch_id
        ),
        "order__created_at",
        date_range=date_range,
    )
    sold = (
        lines.filter(order__status=OrderStatus.PAID)
        .exclude(status=LineStatus.CANCELLED)
        .aggregate(revenue=Sum("total"), cogs=Sum("cogs"))
    )
    kitchen = lines.filter(Q(wasted=True)).aggregate(v=Sum("cogs"))["v"] or zero
    spoiled = (
        apply_date_range(
            StockMovement.objects.filter(
                company_id=company_id,
                branch_id=branch_id,
                movement_type=MovementType.WASTAGE,
                reversed_by__isnull=True,
            ),
            "occurred_at",
            date_range=date_range,
        ).aggregate(
            v=Sum(
                ExpressionWrapper(
                    -F("quantity") * F("unit_cost"),
                    output_field=DecimalField(max_digits=20, decimal_places=6),
                )
            )
        )[
            "v"
        ]
        or zero
    )

    invoiced = get_invoiced_revenue(
        company_id=company_id, branch_id=branch_id, date_range=date_range
    )
    revenue = (sold["revenue"] or zero) + invoiced
    cogs, wastage = sold["cogs"] or zero, kitchen + spoiled
    by_category = list(
        expenses.filter(voided_at__isnull=True)
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    spent = sum((r["total"] for r in by_category), zero)
    gross = revenue - cogs - wastage
    return {
        "revenue": revenue,
        "cogs": cogs,
        "wastage": wastage,
        "gross_profit": gross,
        "expenses": spent,
        "net_profit": gross - spent,
        "by_category": by_category,
    }
