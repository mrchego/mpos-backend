import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.stocktake.graphql.inputs import SaveStockCountsInput, StartStockTakeInput, StockTakeIdInput
from lrb.stocktake.graphql.payload import StockTakeMutationPayload
from lrb.stocktake.services.cancel_stock_take import cancel_stock_take
from lrb.stocktake.services.post_stock_take import post_stock_take
from lrb.stocktake.services.save_counts import save_counts
from lrb.stocktake.services.start_stock_take import start_stock_take


def _run(info, action) -> StockTakeMutationPayload:
    user = get_current_user_or_raise(info)
    branch = get_active_branch(info, user=user)
    try:
        take = action(user, branch)
        return StockTakeMutationPayload(success=True, stock_take_id=take.pk)
    except ApplicationError as e:
        return StockTakeMutationPayload(success=False, errors=[format_application_error(e)])


def _scope(user, branch, stock_take_id) -> dict:
    return {
        "stock_take_id": stock_take_id,
        "company_id": str(user.company_id),
        "branch_id": str(branch.pk),
    }


@strawberry.type
class StockTakeMutation:
    @strawberry.mutation
    @require_permission("stocktake.add_stocktake")
    def start_stock_take(self, info: strawberry.Info, input: StartStockTakeInput) -> StockTakeMutationPayload:
        return _run(info, lambda user, branch: start_stock_take(
            company=user.company, branch=branch, note=input.note, user=user
        ))

    @strawberry.mutation
    @require_permission("stocktake.add_stocktake")
    def save_stock_counts(self, info: strawberry.Info, input: SaveStockCountsInput) -> StockTakeMutationPayload:
        return _run(info, lambda user, branch: save_counts(
            counts=[(c.line_id, c.counted_quantity) for c in input.counts],
            **_scope(user, branch, input.stock_take_id),
        ))

    @strawberry.mutation
    @require_permission("stocktake.post_stocktake")
    def post_stock_take(self, info: strawberry.Info, input: StockTakeIdInput) -> StockTakeMutationPayload:
        return _run(info, lambda user, branch: post_stock_take(
            user=user, **_scope(user, branch, input.stock_take_id)
        ))

    @strawberry.mutation
    @require_permission("stocktake.post_stocktake")
    def cancel_stock_take(self, info: strawberry.Info, input: StockTakeIdInput) -> StockTakeMutationPayload:
        return _run(info, lambda user, branch: cancel_stock_take(
            **_scope(user, branch, input.stock_take_id)
        ))
