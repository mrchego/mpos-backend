from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.cache import cached_read
from lrb.core.clock.ranges import DateRange
from lrb.reports.cache_policies import SALES_REPORT, STOCK_REPORT
from lrb.reports.selectors.require_period import require_period


def _read(policy, *, company_id, branch_id, date_range: DateRange | None) -> dict:
    params = {"branch_id": require_branch_id(branch_id), **require_period(date_range=date_range)}
    return cached_read(policy=policy, company_id=company_id, params=params)


def get_cached_sales_report(*, company_id: str, branch_id: str, date_range: DateRange | None) -> dict:
    return _read(SALES_REPORT, company_id=company_id, branch_id=branch_id, date_range=date_range)


def get_cached_stock_report(*, company_id: str, branch_id: str, date_range: DateRange | None) -> dict:
    return _read(STOCK_REPORT, company_id=company_id, branch_id=branch_id, date_range=date_range)
