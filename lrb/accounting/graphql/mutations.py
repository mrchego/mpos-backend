from dataclasses import asdict

import strawberry

from lrb.accounting.graphql import inputs
from lrb.accounting.graphql.payloads import AccountingPayload
from lrb.accounting.graphql.queries import _scope
from lrb.accounting.services import expenses, setup
from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error


def _run(action) -> AccountingPayload:
    try:
        action()
        return AccountingPayload(success=True)
    except ApplicationError as e:
        return AccountingPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class AccountingMutation:
    @strawberry.mutation
    @require_permission("accounting.add_expense")
    def record_expense(self, info: strawberry.Info, input: inputs.ExpenseInput) -> AccountingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: expenses.record_expense(**_scope(info), user=user, **asdict(input)))

    @strawberry.mutation
    @require_permission("accounting.void_expense")
    def void_expense(self, info: strawberry.Info, expense_id: strawberry.ID, reason: str) -> AccountingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: expenses.void_expense(
            **_scope(info), user=user, expense_id=expense_id, reason=reason))

    @strawberry.mutation
    @require_permission("accounting.manage_setup")
    def create_cost_center(self, info: strawberry.Info, name: str) -> AccountingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: setup.create_cost_center(company_id=user.company_id, name=name))

    @strawberry.mutation
    @require_permission("accounting.manage_setup")
    def create_recurring_expense(self, info: strawberry.Info, input: inputs.RecurringInput) -> AccountingPayload:
        return _run(lambda: setup.create_recurring(**_scope(info), **asdict(input)))

    @strawberry.mutation
    @require_permission("accounting.manage_setup")
    def pay_recurring_expense(self, info: strawberry.Info, input: inputs.PayRecurringInput) -> AccountingPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: setup.pay_recurring(**_scope(info), user=user, **asdict(input)))

    @strawberry.mutation
    @require_permission("accounting.manage_setup")
    def stop_recurring_expense(self, info: strawberry.Info, recurring_id: strawberry.ID) -> AccountingPayload:
        return _run(lambda: setup.stop_recurring(**_scope(info), recurring_id=recurring_id))
