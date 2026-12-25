"""Shared by the sales services. Not a public API.

Lock order, everywhere in this app: branch -> company currency -> shift/order -> stock items (by pk).
"""
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError, BusinessRuleViolationError
from lrb.core.money.company import get_company_currency
from lrb.sales.models import Order, OrderStatus, Shift


def lock_currency(company_id) -> str:
    return get_company_currency(company_id=company_id, lock=True).code


def require_open_shift(*, company_id, branch_id) -> Shift:
    # Locked, so a shift cannot be closed between this check and the sale being saved.
    shift = (
        Shift.objects.select_for_update()
        .filter(company_id=company_id, branch_id=branch_id, closed_at__isnull=True)
        .first()
    )
    if shift is None:
        raise BusinessRuleViolationError(message="No shift is open. Start a shift first.")
    return shift


def lock_open_order(*, company_id, branch_id, order_id) -> Order:
    order = (
        Order.objects.select_for_update()
        .filter(pk=order_id, company_id=company_id, branch_id=branch_id)
        .first()
    )
    if order is None:
        raise AppValidationError(message="Order not found.", field="order_id")
    if order.status == OrderStatus.CANCELLED:
        raise BusinessRuleViolationError(message="This order was cancelled.")
    return order


def require_own_tab(*, order, actor, manage_all: bool) -> None:
    if order.served_by_id != actor.pk and not manage_all:
        raise AppPermissionDeniedError("This tab belongs to another waiter.")
