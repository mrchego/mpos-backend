import re

from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import validate_money_amount
from lrb.sales.models import Order, OrderStatus, Payment, PaymentMethod
from lrb.sales.services._common import lock_currency, lock_open_order, require_open_shift

_MPESA_CODE = re.compile(r"^[A-Z0-9]{8,12}$")


@transaction.atomic
def take_payment(
    *, company_id, branch_id, order_id, received_by, request_id, method: str, amount, reference: str = "",
) -> Order:
    currency = lock_currency(company_id)
    previous = Payment.objects.filter(
        company_id=company_id, branch_id=branch_id, request_id=request_id
    ).first()
    if previous:
        return previous.order
    shift = require_open_shift(company_id=company_id, branch_id=branch_id)
    order = lock_open_order(company_id=company_id, branch_id=branch_id, order_id=order_id)
    if order.status != OrderStatus.OPEN:
        raise BusinessRuleViolationError(message="This bill is already paid.")
    if method not in PaymentMethod.values:
        raise AppValidationError(message="Choose a payment method.", field="method")
    amount = validate_money_amount(amount=amount, currency=currency)
    if amount <= 0 or amount > order.total - order.paid:
        raise AppValidationError(message="Pay more than zero and no more than the balance.", field="amount")
    reference = (reference or "").strip().upper()[:40]
    if method == PaymentMethod.MPESA and not _MPESA_CODE.match(reference):
        raise AppValidationError(message="Enter the M-Pesa transaction code.", field="reference")

    try:
        with transaction.atomic():
            Payment.objects.create(
                company_id=company_id, branch_id=branch_id, order=order, shift=shift, method=method,
                amount=amount, reference=reference, received_by=received_by, request_id=request_id,
            )
    except IntegrityError:
        raise BusinessRuleViolationError(message="That transaction code has already been used.")

    order.paid += amount
    if order.paid == order.total:
        order.status = OrderStatus.PAID
    order.save(update_fields=["paid", "status", "updated_at"])
    return order
