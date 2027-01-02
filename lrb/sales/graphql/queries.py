from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import AppPermissionDeniedError
from lrb.core.money.company import get_company_currency
from lrb.pos.guards import get_pos_context
from lrb.pos.permissions import STATION_PERMISSION
from lrb.sales.graphql.mappers import order_type, shift_type
from lrb.sales.graphql.types import MenuItemType, MenuType, OrderType, ShiftType
from lrb.sales.models import OrderStatus
from lrb.sales.selectors.sales import list_kitchen_orders, list_menu, list_orders, list_shifts


def _pos(info, *codenames):
    """A POS session holding any of these, or running a shared terminal."""
    ctx = get_pos_context(info)
    if not any(user_has_permission(user=ctx.user, codename=c) for c in (*codenames, STATION_PERMISSION)):
        raise AppPermissionDeniedError(f"Missing permission: {codenames[0]}")
    return ctx


@strawberry.type
class SalesQuery:
    @strawberry.field
    def pos_menu(self, info: strawberry.Info) -> MenuType:
        ctx = _pos(info, "pos.sell", "pos.take_payment", "pos.manage_shift")
        currency = get_company_currency(company_id=ctx.user.company_id)
        return MenuType(
            currency=currency.code, decimals=currency.decimals,
            items=[
                MenuItemType(id=p.pk, name=p.name, price=p.price, portions_left=left, barcode=p.barcode, image_url=p.image.url if p.image else None)
                for p, left in list_menu(company_id=ctx.user.company_id, branch_id=ctx.branch_id)
            ],
        )

    @strawberry.field
    def pos_orders(self, info: strawberry.Info, status: str = "open") -> List[OrderType]:
        ctx = _pos(info, "pos.sell", "pos.take_payment")
        rows = list_orders(company_id=ctx.user.company_id, branch_id=ctx.branch_id).filter(status=status)
        # A waiter's own phone shows their own tabs; cashiers and shared terminals see the branch.
        sees_all = any(
            user_has_permission(user=ctx.user, codename=c)
            for c in (STATION_PERMISSION, "pos.take_payment", "sales.manage_all_tabs")
        )
        if not sees_all:
            rows = rows.filter(served_by=ctx.user)
        if status != OrderStatus.OPEN:
            rows = rows[:50]
        return [order_type(o, viewer_id=ctx.user.pk) for o in rows]

    @strawberry.field
    def pos_kitchen_orders(self, info: strawberry.Info) -> List[OrderType]:
        ctx = _pos(info, "pos.view_kitchen", "pos.sell")
        rows = list_kitchen_orders(company_id=ctx.user.company_id, branch_id=ctx.branch_id)
        return [order_type(o, viewer_id=ctx.user.pk) for o in rows]

    @strawberry.field
    def pos_shift(self, info: strawberry.Info) -> Optional[ShiftType]:
        ctx = _pos(info, "pos.manage_shift", "pos.sell", "pos.take_payment")
        # `expected` is stored only at close, so the person counting can't see the target.
        shift = list_shifts(company_id=ctx.user.company_id, branch_id=ctx.branch_id).filter(
            closed_at__isnull=True
        ).first()
        return shift_type(shift) if shift else None

    @strawberry.field
    @require_permission("sales.view_sales")
    def sales_orders(self, info: strawberry.Info, limit: int = 50, offset: int = 0) -> List[OrderType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        start, size = max(offset, 0), min(max(limit, 1), 100)
        rows = list_orders(company_id=user.company_id, branch_id=branch.pk)[start : start + size]
        return [order_type(o) for o in rows]

    @strawberry.field
    @require_permission("sales.view_sales")
    def sales_shifts(self, info: strawberry.Info, limit: int = 30) -> List[ShiftType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        rows = list_shifts(company_id=user.company_id, branch_id=branch.pk)[: min(max(limit, 1), 100)]
        return [shift_type(s) for s in rows]
