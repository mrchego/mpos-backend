from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError
from lrb.inventory.graphql.types import (
    RawMaterialCategoryType,
    RawMaterialType,
    StockMovementType,
)


@strawberry.type
class RawMaterialMutationPayload:
    success: bool
    raw_material: Optional[RawMaterialType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class RawMaterialCategoryMutationPayload:
    success: bool
    category: Optional[RawMaterialCategoryType] = None
    errors: Optional[List[MutationError]] = None


@strawberry.type
class StockMovementMutationPayload:
    success: bool
    movement: Optional[StockMovementType] = None
    errors: Optional[List[MutationError]] = None
