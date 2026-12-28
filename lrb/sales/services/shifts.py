from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from lrb.branches.models import Branch
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import validate_money_amount
from lrb.sales.models import PaymentMethod, Shift, ShiftAmount
from lrb.sales.selectors.sales import shift_takings
from lrb.sales.services._common import lock_currency
from lrb.accounting.selectors.list_expenses import till_expenses

def _clean_amounts(rows: list[dict], *, currency: str) -> dict:
    cleaned = {}
    for row in rows:
        if row["method"] not in PaymentMethod.values or row["method"] in cleaned:
            raise AppValidationError(message="Give each payment method once.", field="amounts")
        cleaned[row["method"]] = validate_money_amount(
            amount=row["amount"], currency=currency, field=row["method"]
        )
    return cleaned


@transaction.atomic
def open_shift(*, company, branch, user, amounts: list[dict]) -> Shift:
    Branch.objects.select_for_update(no_key=True).get(pk=branch.pk, company=company)
    if Shift.objects.filter(branch=branch, closed_at__isnull=True).exists():
        raise BusinessRuleViolationError(message="A shift is already open in this branch.")
    opening = _clean_amounts(amounts, currency=lock_currency(company.pk))
    last = Shift.objects.filter(branch=branch).aggregate(n=Max("number"))["n"] or 0
    shift = Shift.objects.create(
        company=company, branch=branch, number=last + 1, opened_by=user, opened_at=timezone.now()
    )
    ShiftAmount.objects.bulk_create(
        [ShiftAmount(shift=shift, method=m, opening=opening.get(m, 0)) for m in PaymentMethod.values]
    )
    return shift


@transaction.atomic
def close_shift(
    *, company_id, branch_id, shift_id, user, counted: list[dict], note: str = "", close_any: bool = False,
) -> Shift:
    currency = lock_currency(company_id)
    shift = (
        Shift.objects.select_for_update()
        .filter(pk=shift_id, company_id=company_id, branch_id=branch_id)
        .first()
    )
    if shift is None:
        raise AppValidationError(message="Shift not found.", field="shift_id")
    if shift.closed_at:
        raise BusinessRuleViolationError(message="This shift is already closed.")
    if shift.opened_by_id != user.pk and not close_any:
        raise AppPermissionDeniedError("Only the person who opened this shift can close it.")
    counts = _clean_amounts(counted, currency=currency)
    if set(counts) != set(PaymentMethod.values):
        raise AppValidationError(message="Count every payment method, even if it is zero.", field="amounts")

    takings = shift_takings(shift=shift)
    spent = till_expenses(shift=shift)
    for row in shift.amounts.all():
        row.expected = row.opening + takings.get(row.method, 0) - spent.get(row.method, 0)
        row.counted = counts[row.method]
        row.save(update_fields=["expected", "counted", "updated_at"])
    shift.closed_at = timezone.now()
    shift.closed_by = user
    shift.note = (note or "").strip()[:500]
    shift.save(update_fields=["closed_at", "closed_by", "note", "updated_at"])
    return shift
