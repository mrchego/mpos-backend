from lrb.core.cache import CachePolicy, Consistency, register_policy

# Keyed by branch AND date range, so there is no single key to invalidate on each sale.
# A short TTL is the whole freshness guarantee: a report is at most 60 seconds behind.
SALES_REPORT = register_policy(
    CachePolicy(
        name="reports.sales",
        owner="reports",
        consistency=Consistency.BOUNDED_STALE,
        ttl=60,
        description="Per-branch sales totals and breakdowns for one date range.",
        loader="lrb.reports.selectors.get_sales_report.get_sales_report",
    )
)

STOCK_REPORT = register_policy(
    CachePolicy(
        name="reports.stock",
        owner="reports",
        consistency=Consistency.BOUNDED_STALE,
        ttl=60,
        description="Per-branch stock value, usage and losses for one date range.",
        loader="lrb.reports.selectors.get_stock_report.get_stock_report",
    )
)
