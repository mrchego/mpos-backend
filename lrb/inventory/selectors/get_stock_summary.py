from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum

from lrb.inventory.models import RawMaterial


def get_stock_summary(*, company_id: str, branch_id: str) -> dict:
    """Loader for the cached summary. Takes plain strings, returns plain JSON-able values."""
    qs = RawMaterial.objects.filter(company_id=company_id, branch_id=branch_id, is_active=True)
    value = ExpressionWrapper(
        F("stock_item__quantity_on_hand") * F("stock_item__average_cost"),
        output_field=DecimalField(max_digits=30, decimal_places=9),
    )
    totals = qs.aggregate(
        raw_material_count=Count("id"),
        low_stock_count=Count(
            "id",
            filter=Q(reorder_level__gt=0, stock_item__quantity_on_hand__lte=F("reorder_level")),
        ),
        stock_value=Sum(value),
    )
    return {
        "raw_material_count": totals["raw_material_count"] or 0,
        "low_stock_count": totals["low_stock_count"] or 0,
        # str, not Decimal: cache values are serialised and Decimal is not JSON.
        "stock_value": str((totals["stock_value"] or Decimal(0)).quantize(Decimal("0.001"))),
    }
