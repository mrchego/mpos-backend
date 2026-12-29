import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.graphql.clock import DateRangeInput
from lrb.reports.graphql import mappers, types
from lrb.reports.selectors.cached_reports import get_cached_sales_report, get_cached_stock_report


def _args(info, user, date_range: DateRangeInput) -> dict:
    # Company and branch come from the session, never from the client.
    return {"company_id": user.company_id,
            "branch_id": get_active_branch(info, user=user).pk,
            "date_range": date_range.to_domain()}


@strawberry.type
class ReportQuery:
    @strawberry.field
    @require_permission("reports.view_sales_report")
    def sales_report(self, info: strawberry.Info, date_range: DateRangeInput) -> types.SalesReportType:
        user = get_current_user_or_raise(info)
        margins = user_has_permission(user=user, codename="reports.view_margins")
        data = get_cached_sales_report(**_args(info, user, date_range))
        return mappers.to_sales_report(data, margins=margins)

    @strawberry.field
    @require_permission("reports.view_stock_report")
    def stock_report(self, info: strawberry.Info, date_range: DateRangeInput) -> types.StockReportType:
        user = get_current_user_or_raise(info)
        return mappers.to_stock_report(get_cached_stock_report(**_args(info, user, date_range)))
