from lrb.core.cache import CachePolicy, Consistency, register_policy

RECEIVABLES_SUMMARY = register_policy(
    CachePolicy(
        name="customers.receivables_summary",
        owner="customers",
        consistency=Consistency.BOUNDED_STALE,
        ttl=60,
        stale_ttl=300,
        description="Company totals owed, overdue and held in wallets. Display only.",
        loader="lrb.customers.selectors.get_receivables_summary.get_receivables_summary",
    )
)
