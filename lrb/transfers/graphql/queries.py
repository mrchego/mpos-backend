from typing import List

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.transfers.graphql.types import StockTransferType, TransferDestinationType
from lrb.transfers.selectors.list_stock_transfers import list_stock_transfers
from lrb.transfers.selectors.list_transfer_destinations import list_transfer_destinations


@strawberry.type
class TransferQuery:
    @strawberry.field
    @require_permission("transfers.view_transfer")
    def stock_transfers(
        self, info: strawberry.Info, limit: int = 20, offset: int = 0
    ) -> List[StockTransferType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        rows, _total = list_stock_transfers(
            company_id=str(user.company_id),
            branch_id=str(branch.pk),
            limit=min(max(limit, 1), 100),
            offset=max(offset, 0),
        )
        return [StockTransferType.from_model(t) for t in rows]

    @strawberry.field
    @require_permission("transfers.add_transfer")
    def transfer_destinations(self, info: strawberry.Info) -> List[TransferDestinationType]:
        user = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=user)
        rows = list_transfer_destinations(
            company_id=str(user.company_id), from_branch_id=str(branch.pk)
        )
        return [TransferDestinationType(id=b.pk, name=b.name) for b in rows]