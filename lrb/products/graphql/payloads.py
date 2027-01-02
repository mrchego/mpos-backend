from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError
from lrb.core.graphql.payloads import BulkActionFailure, BulkActionPayload
from lrb.products.graphql.types import ImportRowError, ProductCategoryType, ProductType


@strawberry.type
class ProductMutationPayload:
    success:bool
    product: Optional[ProductType] = None
    errors: Optional[List[MutationError]] = None

@strawberry.type
class ProductCategoryMutationPayload:
    success: bool
    category: Optional[ProductCategoryType] = None
    errors: Optional[List[MutationError]] = None
    
ProductBulkActionFailure = BulkActionFailure
BulkProductActionPayload = BulkActionPayload


@strawberry.type
class ImportProductsPayload:
    success: bool
    applied: bool = False
    created: int = 0
    updated: int = 0
    skipped: int = 0
    new_categories: List[str] = strawberry.field(default_factory=list)
    row_errors: List[ImportRowError] = strawberry.field(default_factory=list)
    errors: Optional[List[MutationError]] = None
