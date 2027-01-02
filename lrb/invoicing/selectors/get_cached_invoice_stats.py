from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.cache import cached_read
from lrb.invoicing.cache_policies import INVOICE_STATS


def get_cached_invoice_stats(*, company_id: str, branch_id: str) -> dict:
    return cached_read(
        policy=INVOICE_STATS, company_id=company_id,
        params={"branch_id": require_branch_id(branch_id)},
    )
