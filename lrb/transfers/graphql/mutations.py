import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.transfers.graphql.inputs import CreateStockTransferInput
from lrb.transfers.graphql.payloads import StockTransferMutationPayload
from lrb.transfers.services.create_stock_transfer import create_stock_transfer


@strawberry.type
class TransferMutation:
    @strawberry.mutation
    @require_permission("transfers.add_transfer")
    def create_stock_transfer(
        self, info: strawberry.Info, input: CreateStockTransferInput
    ) -> StockTransferMutationPayload:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        try:
            create_stock_transfer(
                company=user.company,
                from_branch=branch,
                to_branch_id=input.to_branch_id,
                lines=[(line.raw_material_id, line.quantity) for line in input.lines],
                note=input.note,
                user=user,
            )
            return StockTransferMutationPayload(success=True)
        except ApplicationError as e:
            return StockTransferMutationPayload(success=False, errors=[format_application_error(e)])
