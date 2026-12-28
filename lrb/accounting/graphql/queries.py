from typing import List, Optional

import strawberry

from lrb.accounting.graphql import types
from lrb.accounting.selectors.get_profit_loss import get_profit_loss
from lrb.accounting.selectors.list_expenses import list_cost_centers, list_expenses, list_recurring
from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.graphql.clock import DateRangeInput
from lrb.core.pagination import paginate_queryset


def _scope(info) -> dict:
    user = get_current_user_or_raise(info)
    return {"company_id": user.company_id, "branch_id": get_active_branch(info, user=user).pk}


def _range(value):
    return value.to_domain() if value else None


@strawberry.type
class AccountingQuery:
    @strawberry.field
    @require_permission("accounting.view_expense")
    def expense_page(self, info: strawberry.Info, date_range: Optional[DateRangeInput] = None,
                     limit: int = 20, offset: int = 0) -> types.ExpensePageType:
        rows, total = paginate_queryset(
            list_expenses(**_scope(info), date_range=_range(date_range)), limit=limit, offset=offset)
        return types.ExpensePageType(total_count=total, items=[types.ExpenseType(
            id=e.pk, category=e.category, description=e.description, amount=e.amount, method=e.method,
            spent_on=e.spent_on, cost_center=e.cost_center.name if e.cost_center else None,
            from_till=e.shift_id is not None, voided=e.voided_at is not None) for e in rows])

    @strawberry.field
    @require_permission("accounting.view_expense")
    def cost_centers(self, info: strawberry.Info) -> List[types.CostCenterType]:
        user = get_current_user_or_raise(info)
        return [types.CostCenterType(id=c.pk, name=c.name) for c in list_cost_centers(company_id=user.company_id)]

    @strawberry.field
    @require_permission("accounting.manage_setup")
    def recurring_expenses(self, info: strawberry.Info) -> List[types.RecurringType]:
        return [types.RecurringType(id=r.pk, description=r.description, amount=r.amount, next_due=r.next_due)
                for r in list_recurring(**_scope(info))]

    @strawberry.field
    @require_permission("accounting.view_profit_loss")
    def profit_loss(self, info: strawberry.Info,
                    date_range: Optional[DateRangeInput] = None) -> types.ProfitLossType:
        data = get_profit_loss(**_scope(info), date_range=_range(date_range))
        rows = [types.CategoryTotalType(**r) for r in data.pop("by_category")]
        return types.ProfitLossType(by_category=rows, **data)
