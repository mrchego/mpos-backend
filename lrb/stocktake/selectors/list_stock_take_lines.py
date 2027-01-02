from lrb.stocktake.models import StockTake


def list_stock_take_lines(*, stock_take: StockTake):
    """The take must already be scoped to the caller's company and branch."""
    return stock_take.lines.select_related("material__stock_item").order_by("material__name")
