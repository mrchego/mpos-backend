from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.cache import cached_read
from lrb.dashboard.cache_policies import PRODUCT_STATS, USER_STATS


def get_cached_product_stats(*, company_id: str, branch_id: str) -> dict:
    # One cache entry per (company, branch): the branch id is part of the key, so branch A's
    # numbers can never be served to branch B. The loader receives it as a keyword argument.
    branch_id = require_branch_id(branch_id)
    return cached_read(
        policy=PRODUCT_STATS, company_id=company_id, params={"branch_id": branch_id}
    )


def get_cached_user_stats(*, company_id: str) -> dict:
    # Users are company-wide (staff can work in several branches), so no branch here.
    return cached_read(policy=USER_STATS, company_id=company_id)
