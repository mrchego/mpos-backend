from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class StockTransferMutationPayload:
    success: bool
    errors: Optional[List[MutationError]] = None
