from django.db import transaction
from django.db.models import Max, Sum

from lrb.branches.models import Branch
from lrb.core.exceptions import AppPermissionDeniedError, AppValidationError, BusinessRuleViolationError
from lrb.core.money.amounts import quantize_money
from lrb.core.quantity import quantize_unit_cost
from lrb.inventory.models import MovementType, StockItem, StockMovement
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.inventory.services.reverse_stock_movement import reverse_stock_movement
from lrb.products.models import Product
from lrb.recipes.selectors.list_recipes import recipes_for_branch
from lrb.recipes.services.consume_recipe import consume_recipe
from lrb.sales.models import LineStatus, Order, OrderKind, OrderLine, OrderStatus
from lrb.sales.services._common import lock_currency, lock_open_order, require_open_shift, require_own_tab

MAX_LINES = 50
MAX_QUANTITY = 999
_REFERENCE = "order_line"


def _lock_stock(ids) -> None:
    list(StockItem.objects.select_for_update().filter(pk__in=ids).order_by("pk"))


def _recompute(order) -> None:
    order.total = order.lines.exclude(status=LineStatus.CANCELLED).aggregate(t=Sum("total"))["t"] or 0
    if order.paid > order.total:
        raise BusinessRuleViolationError(message="More has been paid than the bill would be. A refund is needed first.")
    if order.total == 0:
        order.status = OrderStatus.CANCELLED
    else:
        order.status = OrderStatus.PAID if order.paid == order.total else OrderStatus.OPEN
    order.save(update_fields=["total", "status", "updated_at"])


def _append_lines(*, order, lines: list[dict], batch_id, actor, currency: str) -> None:
    """Price, save and deduct stock for new lines. The caller holds the transaction."""
    if not lines or len(lines) > MAX_LINES:
        raise AppValidationError(message=f"Send between 1 and {MAX_LINES} items.", field="lines")
    for line in lines:
        if not 1 <= line["quantity"] <= MAX_QUANTITY:
            raise AppValidationError(message=f"Quantity must be 1 to {MAX_QUANTITY}.", field="quantity")

    scope = {"company_id": order.company_id, "branch_id": order.branch_id}
    ids = {str(line["product_id"]) for line in lines}
    # Prices come from the database, never from the client.
    products = {str(p.pk): p for p in Product.objects.filter(pk__in=ids, is_active=True, **scope)}
    if len(products) != len(ids):
        raise AppValidationError(message="An item is no longer on the menu.", field="lines")

    company_id, branch_id = str(order.company_id), str(order.branch_id)
    recipes = recipes_for_branch(company_id=company_id, branch_id=branch_id).filter(product_id__in=ids)
    # Lock EVERY ingredient of the whole ticket before deducting any, or two tills can deadlock.
    _lock_stock({l.raw_material.stock_item_id for r in recipes for l in r.lines.all()})

    for line in lines:
        product = products[str(line["product_id"])]
        row = OrderLine.objects.create(
            order=order, product=product, name=product.name, unit_price=product.price,
            quantity=line["quantity"], batch_id=batch_id,
            total=quantize_money(product.price * line["quantity"], currency=currency),
            note=(line.get("note") or "").strip()[:200],
        )
        try:
            cogs = consume_recipe(
                company_id=company_id, branch_id=branch_id, product_id=product.pk,
                portions=line["quantity"], reference_type=_REFERENCE, reference_id=row.pk, user=actor,
            )
        except BusinessRuleViolationError as e:
            raise BusinessRuleViolationError(message=f"{product.name}: {e.message}")
        if cogs:
            row.cogs = quantize_unit_cost(cogs)
            row.save(update_fields=["cogs", "updated_at"])


@transaction.atomic
def create_order(
    *, company, branch, served_by, operator, request_id, lines: list[dict],
    kind: str = OrderKind.DINE_IN, label: str = "",
) -> Order:
    # NO KEY UPDATE: serialises numbering without blocking rows that merely reference the branch.
    Branch.objects.select_for_update(no_key=True).get(pk=branch.pk, company=company)
    existing = Order.objects.filter(company=company, branch=branch, request_id=request_id).first()
    if existing:
        return existing
    if kind not in OrderKind.values:
        raise AppValidationError(message="Unknown order type.", field="kind")

    currency = lock_currency(company.pk)
    shift = require_open_shift(company_id=company.pk, branch_id=branch.pk)
    last = Order.objects.filter(branch=branch).aggregate(n=Max("number"))["n"] or 0
    order = Order.objects.create(
        company=company, branch=branch, shift=shift, number=last + 1, kind=kind,
        label=(label or "").strip()[:80], served_by=served_by, created_by=operator, request_id=request_id,
    )
    _append_lines(order=order, lines=lines, batch_id=request_id, actor=served_by, currency=currency)
    _recompute(order)
    return order


@transaction.atomic
def add_lines(
    *, company_id, branch_id, order_id, actor, request_id, lines: list[dict], manage_all: bool = False,
) -> Order:
    currency = lock_currency(company_id)
    require_open_shift(company_id=company_id, branch_id=branch_id)
    order = lock_open_order(company_id=company_id, branch_id=branch_id, order_id=order_id)
    require_own_tab(order=order, actor=actor, manage_all=manage_all)
    if order.lines.filter(batch_id=request_id).exists():
        return order  # a retry of a request that already succeeded
    if order.status != OrderStatus.OPEN:
        raise BusinessRuleViolationError(message="This bill is already paid. Open a new tab.")
    _append_lines(order=order, lines=lines, batch_id=request_id, actor=actor, currency=currency)
    _recompute(order)
    return order


@transaction.atomic
def cancel_line(
    *, company_id, branch_id, line_id, actor, reason: str,
    can_void: bool = False, manage_all: bool = False,
) -> Order:
    """Kitchen not started: the ingredients go back. Started: they are recorded as wastage."""
    reason = (reason or "").strip()[:200]
    if len(reason) < 3:
        raise AppValidationError(message="Say why this item is being cancelled.", field="reason")
    lock_currency(company_id)
    found = OrderLine.objects.filter(
        pk=line_id, order__company_id=company_id, order__branch_id=branch_id
    ).values_list("order_id", flat=True).first()
    if found is None:
        raise AppValidationError(message="Item not found.", field="line_id")
    order = lock_open_order(company_id=company_id, branch_id=branch_id, order_id=found)
    require_own_tab(order=order, actor=actor, manage_all=manage_all)
    line = order.lines.get(pk=line_id)
    if line.status == LineStatus.CANCELLED:
        return order
    started = line.status != LineStatus.NEW
    if started and not can_void:
        raise AppPermissionDeniedError("The kitchen already started this. You need permission to void it.")

    movements = list(StockMovement.objects.filter(
        company_id=company_id, branch_id=branch_id, reference_type=_REFERENCE,
        reference_id=line.pk, movement_type=MovementType.USAGE,
    ))
    _lock_stock({m.stock_item_id for m in movements})
    for movement in movements:
        reverse_stock_movement(
            movement_id=movement.pk, company_id=str(company_id), branch_id=str(branch_id),
            note=reason, user=actor,
        )
        if started:  # the food exists and is thrown away: move it from "sold" to "wasted"
            post_stock_movement(
                company_id=str(company_id), branch_id=str(branch_id),
                stock_item_id=movement.stock_item_id, movement_type=MovementType.WASTAGE,
                quantity=abs(movement.quantity), reference_type=_REFERENCE, reference_id=line.pk,
                note=reason, user=actor,
            )

    line.status = LineStatus.CANCELLED
    line.wasted = started and bool(movements)
    line.cogs = 0
    line.cancelled_by = actor
    line.cancel_reason = reason
    line.save(update_fields=["status", "wasted", "cogs", "cancelled_by", "cancel_reason", "updated_at"])
    _recompute(order)
    return order
