from django.db.models import Sum

from lrb.accounting.models import CostCenter, Expense, RecurringExpense
from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.clock.ranges import apply_date_range
from lrb.core.tenancy import require_company_id


def _scope(company_id, branch_id):
    return {"company_id": require_company_id(company_id), "branch_id": require_branch_id(branch_id)}


def list_expenses(*, company_id, branch_id, date_range=None):
    qs = Expense.objects.filter(**_scope(company_id, branch_id)).select_related("cost_center")
    return apply_date_range(qs, "spent_on", date_range=date_range, kind="date")


def list_recurring(*, company_id, branch_id):
    return RecurringExpense.objects.filter(is_active=True, **_scope(company_id, branch_id)).select_related("cost_center")


def list_cost_centers(*, company_id):
    return CostCenter.objects.filter(company_id=require_company_id(company_id))


def till_expenses(*, shift) -> dict:
    """{method: money paid out of the till during this shift}."""
    rows = (Expense.objects.filter(shift=shift, voided_at__isnull=True)
            .values("method").annotate(total=Sum("amount")).order_by())
    return {r["method"]: r["total"] for r in rows}
