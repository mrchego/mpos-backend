from typing import List, Optional

import strawberry

from lrb.branches.graphql.types import BranchType
from lrb.core.graphql.errors import MutationError


@strawberry.type
class BranchMutationPayload:
    success: bool
    branch: Optional[BranchType] = None
    errors: Optional[List[MutationError]] = None
