from lrb.core.cache import cached_read
from lrb.customers.cache_policies import RECEIVABLES_SUMMARY


def get_cached_receivables_summary(*, company_id: str) -> dict:
    return cached_read(policy=RECEIVABLES_SUMMARY, company_id=company_id)
