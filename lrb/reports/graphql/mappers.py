from decimal import Decimal

from lrb.reports.graphql import types


def to_sales_row(row: dict, *, margins: bool) -> types.SalesRowType:
    # Hidden on the server. Hiding a column in React would still send the numbers.
    return types.SalesRowType(
        label=row["label"], quantity=row["quantity"], orders=row["orders"],
        revenue=Decimal(row["revenue"]),
        cogs=Decimal(row["cogs"]) if margins else None,
        gross_profit=Decimal(row["gross_profit"]) if margins else None,
    )


def to_sales_report(data: dict, *, margins: bool) -> types.SalesReportType:
    groups = {
        key: [to_sales_row(r, margins=margins) for r in data[key]]
        for key in ("by_day", "by_hour", "by_product", "by_staff", "by_kind")
    }
    return types.SalesReportType(
        totals=to_sales_row(data["totals"], margins=margins),
        payments=[types.PaymentTotalType(method=p["method"], total=Decimal(p["total"]))
                  for p in data["payments"]],
        **groups,
    )


def to_stock_report(data: dict) -> types.StockReportType:
    return types.StockReportType(
        value_on_hand=Decimal(data["value_on_hand"]),
        by_type=[types.MovementValueType(movement_type=r["movement_type"], value=Decimal(r["value"]))
                 for r in data["by_type"]],
        top_used=[types.UsedMaterialType(name=r["name"], unit=r["unit"],
                  quantity=Decimal(r["quantity"]), value=Decimal(r["value"])) for r in data["top_used"]],
        low_stock=[types.LowStockType(name=r["name"], unit=r["unit"], on_hand=Decimal(r["on_hand"]),
                   reorder_level=Decimal(r["reorder_level"])) for r in data["low_stock"]],
    )
