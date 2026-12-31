from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.graphql.clock import DateRangeInput
from lrb.products.graphql.inputs import ProductIdInput
from lrb.products.graphql.types import ProductCategoryType, ProductConnection, ProductType
from lrb.products.selectors.get_product import get_product
from lrb.products.selectors.list_products import list_products
from lrb.products.selectors.list_categories import list_categories

@strawberry.type
class ProductQuery:
    @strawberry.field
    @require_permission("products.view_product")
    def product(
        self, info: strawberry.Info, input: ProductIdInput
    ) -> Optional[ProductType]:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        return get_product(
            product_id=input.product_id,
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
        )

    @strawberry.field
    @require_permission("products.view_product")
    def products(
        self,
        info: strawberry.Info,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        created: Optional[DateRangeInput] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> ProductConnection:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        items, total_count = list_products(
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
            is_active=is_active,
            search=search,
            created=created.to_domain() if created else None,
            limit=limit,
            offset=offset,
        )
        return ProductConnection(items=items, total_count=total_count)

@strawberry.type
class ProductCategoryQuery:
    @strawberry.field
    @require_permission("products.view_product")
    def product_categories(self, info: strawberry.Info) -> List[ProductCategoryType]:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        return list_categories(company_id=str(current.company_id), branch_id=str(branch.pk))
