from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.cache import cached_read
from lrb.inventory.cache_policies import STOCK_SUMMARY


def get_cached_stock_summary(*, company_id: str, branch_id: str) -> dict:
    # Per (company, branch), like the dashboard product stats: branch A's numbers can never
    # be served to branch B.
    branch_id = require_branch_id(branch_id)
    return cached_read(policy=STOCK_SUMMARY, company_id=company_id, params={"branch_id": branch_id})
