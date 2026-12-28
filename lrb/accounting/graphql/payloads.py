from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class AccountingPayload:
    success: bool
    errors: Optional[List[MutationError]] = None
