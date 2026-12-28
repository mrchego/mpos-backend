from django.db import transaction
from django.utils import timezone

from lrb.accounting.models import Expense
from lrb.accounting.services._common import clean_bill
from lrb.core.clock.core import local_today
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.sales.models import PaymentMethod, Shift
from lrb.sales.services._common import require_open_shift


@transaction.atomic
def record_expense(*, company_id, branch_id, user, category, description, amount, method, request_id,
                   from_till: bool = False, spent_on=None, cost_center_id=None) -> Expense:
    data = clean_bill(company_id=company_id, category=category, description=description,
                      amount=amount, cost_center_id=cost_center_id)
    previous = Expense.objects.filter(company_id=company_id, request_id=request_id).first()
    if previous:
        return previous
    if method not in PaymentMethod.values:
        raise AppValidationError(message="Choose a payment method.", field="method")
    today = local_today()
    spent_on = today if from_till else spent_on or today
    if spent_on > today:
        raise AppValidationError(message="The date cannot be in the future.", field="spent_on")
    shift = require_open_shift(company_id=company_id, branch_id=branch_id) if from_till else None
    return Expense.objects.create(company_id=company_id, branch_id=branch_id, created_by=user, method=method,
                                  spent_on=spent_on, shift=shift, request_id=request_id, **data)


@transaction.atomic
def void_expense(*, company_id, branch_id, user, expense_id, reason: str) -> Expense:
    expense = Expense.objects.select_for_update().filter(
        pk=expense_id, company_id=company_id, branch_id=branch_id).first()
    if expense is None:
        raise AppValidationError(message="Expense not found.", field="expense_id")
    reason = (reason or "").strip()[:200]
    if not reason:
        raise AppValidationError(message="Say why.", field="reason")
    if expense.voided_at:
        raise BusinessRuleViolationError(message="Already voided.")
    if expense.shift_id and Shift.objects.select_for_update().get(pk=expense.shift_id).closed_at:
        raise BusinessRuleViolationError(message="Its shift is closed, so the till count is final.")
    expense.voided_at, expense.voided_by, expense.void_reason = timezone.now(), user, reason
    expense.save(update_fields=["voided_at", "voided_by", "void_reason", "updated_at"])
    return expense
