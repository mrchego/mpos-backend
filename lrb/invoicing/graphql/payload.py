from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class InvoicingPayload:
    success: bool
    invoice_id: Optional[strawberry.ID] = None
    errors: Optional[List[MutationError]] = None
