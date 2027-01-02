from lrb.core.cache import CachePolicy, Consistency, register_policy

INVOICE_STATS = register_policy(
    CachePolicy(
        name="invoicing.stats",
        owner="invoicing",
        consistency=Consistency.BOUNDED_STALE,
        ttl=60,
        stale_ttl=300,
        description="Per-branch invoice totals for this month. Display only.",
        loader="lrb.invoicing.selectors.get_invoice_stats.get_invoice_stats",
    )
)
