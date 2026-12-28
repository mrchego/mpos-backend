import calendar

from django.db import IntegrityError, transaction

from lrb.accounting.models import CostCenter, RecurringExpense
from lrb.accounting.services._common import clean_bill
from lrb.accounting.services.expenses import record_expense
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError


@transaction.atomic
def create_cost_center(*, company_id, name: str) -> CostCenter:
    name = (name or "").strip()
    if not name or len(name) > 80:
        raise AppValidationError(message="Name it in 1 to 80 characters.", field="name")
    try:
        with transaction.atomic():
            return CostCenter.objects.create(company_id=company_id, name=name)
    except IntegrityError:
        raise BusinessRuleViolationError(message="That cost centre already exists.")


@transaction.atomic
def create_recurring(*, company_id, branch_id, category, description, amount, next_due,
                     cost_center_id=None) -> RecurringExpense:
    data = clean_bill(company_id=company_id, category=category, description=description,
                      amount=amount, cost_center_id=cost_center_id)
    return RecurringExpense.objects.create(company_id=company_id, branch_id=branch_id, next_due=next_due,
                                           day_of_month=next_due.day, **data)


def _lock(company_id, branch_id, recurring_id):
    row = RecurringExpense.objects.select_for_update().filter(
        pk=recurring_id, company_id=company_id, branch_id=branch_id, is_active=True).first()
    if row is None:
        raise AppValidationError(message="Recurring bill not found.", field="recurring_id")
    return row


@transaction.atomic
def pay_recurring(*, company_id, branch_id, user, recurring_id, method, due_on, request_id):
    row = _lock(company_id, branch_id, recurring_id)
    if row.next_due != due_on:
        raise BusinessRuleViolationError(message="This month was already recorded. Refresh the page.")
    expense = record_expense(
        company_id=company_id, branch_id=branch_id, user=user, category=row.category,
        description=row.description, amount=row.amount, method=method, request_id=request_id,
        cost_center_id=row.cost_center_id)
    year, month = divmod(row.next_due.year * 12 + row.next_due.month, 12)
    day = min(row.day_of_month, calendar.monthrange(year, month + 1)[1])
    row.next_due = row.next_due.replace(year=year, month=month + 1, day=day)
    row.save(update_fields=["next_due", "updated_at"])
    return expense


@transaction.atomic
def stop_recurring(*, company_id, branch_id, recurring_id):
    row = _lock(company_id, branch_id, recurring_id)
    row.is_active = False
    row.save(update_fields=["is_active", "updated_at"])
