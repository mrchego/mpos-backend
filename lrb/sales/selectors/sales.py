from django.db.models import Sum

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.products.models import Product
from lrb.recipes.costing import portions_available
from lrb.recipes.selectors.list_recipes import recipes_for_branch
from lrb.sales.models import LineStatus, Order, OrderStatus, Payment, Shift


def _scope(company_id, branch_id) -> dict:
    return {"company_id": require_company_id(company_id), "branch_id": require_branch_id(branch_id)}


def list_menu(*, company_id, branch_id) -> list[tuple]:
    """[(product, portions_left | None)]. None = no recipe, so nothing to run out of."""
    scope = _scope(company_id, branch_id)
    left = {r.product_id: portions_available(r) for r in recipes_for_branch(company_id=company_id, branch_id=branch_id)}
    products = Product.objects.filter(is_active=True, **scope).order_by("name", "pk")
    return [(p, left.get(p.pk)) for p in products]


def list_orders(*, company_id, branch_id):
    return (
        Order.objects.filter(**_scope(company_id, branch_id))
        .select_related("served_by")
        .prefetch_related("lines")
        .order_by("-created_at")
    )


def list_kitchen_orders(*, company_id, branch_id):
    """Oldest first: the kitchen cooks in the order tickets arrived."""
    active = [LineStatus.NEW, LineStatus.PREPARING, LineStatus.READY]
    ids = (
        Order.objects.filter(lines__status__in=active, **_scope(company_id, branch_id))
        .exclude(status=OrderStatus.CANCELLED)
        .values("pk")
    )
    return list_orders(company_id=company_id, branch_id=branch_id).filter(pk__in=ids).order_by("created_at")


def get_open_shift(*, company_id, branch_id):
    return Shift.objects.filter(closed_at__isnull=True, **_scope(company_id, branch_id)).first()


def list_shifts(*, company_id, branch_id):
    return (
        Shift.objects.filter(**_scope(company_id, branch_id))
        .select_related("opened_by", "closed_by")
        .prefetch_related("amounts")
        .order_by("-opened_at")
    )


def shift_takings(*, shift) -> dict:
    """{method: money received during this shift}."""
    rows = Payment.objects.filter(shift=shift).values("method").annotate(total=Sum("amount"))
    return {r["method"]: r["total"] for r in rows}
