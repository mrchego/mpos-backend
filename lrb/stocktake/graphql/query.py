from typing import Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.stocktake.graphql.types import (
    StockTakeLineType,
    StockTakePageType,
    StockTakeSummaryType,
    StockTakeType,
)
from lrb.stocktake.selectors.get_stock_take import get_stock_take
from lrb.stocktake.selectors.list_stock_take_lines import list_stock_take_lines
from lrb.stocktake.selectors.list_stock_takes import list_stock_takes


def _line(line, *, reveal: bool) -> StockTakeLineType:
    variance = line.variance if reveal else None
    # Draft lines have no frozen cost yet, so preview at today's average.
    cost = line.unit_cost or line.material.stock_item.average_cost
    return StockTakeLineType(
        id=line.pk,
        name=line.material.name,
        code=line.material.code,
        unit=line.material.unit,
        counted_quantity=line.counted_quantity,
        expected_quantity=line.expected_quantity if reveal else None,
        variance=variance,
        variance_value=None if variance is None else variance * cost,
    )


@strawberry.type
class StockTakeQuery:
    @strawberry.field
    @require_permission("stocktake.view_stocktake")
    def stock_takes(self, info: strawberry.Info, limit: int = 20, offset: int = 0) -> StockTakePageType:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        items, total_count = list_stock_takes(
            company_id=str(user.company_id), branch_id=str(branch.pk), limit=limit, offset=offset
        )
        return StockTakePageType(
            items=[
                StockTakeSummaryType(
                    id=t.pk,
                    status=t.status,
                    note=t.note,
                    created_at=t.created_at,
                    line_count=t.line_count,
                    counted_count=t.counted_count,
                )
                for t in items
            ],
            total_count=total_count,
        )

    @strawberry.field
    @require_permission("stocktake.view_stocktake")
    def stock_take(self, info: strawberry.Info, id: strawberry.ID) -> Optional[StockTakeType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        take = get_stock_take(stock_take_id=id, company_id=str(user.company_id), branch_id=str(branch.pk))
        if take is None:
            return None
        reveal = user_has_permission(user=user, codename="stocktake.post_stocktake")
        return StockTakeType(
            id=take.pk,
            status=take.status,
            note=take.note,
            created_at=take.created_at,
            posted_at=take.posted_at,
            lines=[_line(line, reveal=reveal) for line in list_stock_take_lines(stock_take=take)],
        )
