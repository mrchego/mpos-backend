from lrb.core.cache import CachePolicy, Consistency, register_policy

# Stock moves with every sale, so this is allowed to be a little stale but is cleared the
# moment any StockItem or RawMaterial in the branch changes (see signals.py). The TTL is
# only the safety net. The numbers that must be exact - quantity_on_hand, average_cost -
# are NOT read from here: they live on StockItem and are always current.
STOCK_SUMMARY = register_policy(
    CachePolicy(
        name="inventory.stock_summary",
        owner="inventory",
        consistency=Consistency.BOUNDED_STALE,
        ttl=60,
        stale_ttl=300,
        description="Per-branch raw material count, low-stock count and stock value.",
        loader="lrb.inventory.selectors.get_stock_summary.get_stock_summary",
    )
)
