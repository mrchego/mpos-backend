from typing import Iterable, Optional

from django.db import transaction
from django.db.models.functions import Now

from lrb.core.exceptions import AppValidationError
from lrb.products.selectors.get_category import get_category
from lrb.products.selectors.get_products_by_ids import get_products_by_ids


@transaction.atomic
def assign_category(
    *, product_ids: Iterable[str], category_id: Optional[str], company_id: str, branch_id: str
) -> int:
    """All or nothing. category_id=None removes the category."""
    ids = {str(pid) for pid in product_ids}
    if not ids or len(ids) > 200:
        raise AppValidationError(message="Choose 1 to 200 products.", field="product_ids")
    category = None
    if category_id:
        category = get_category(
            category_id=category_id, company_id=company_id, branch_id=branch_id, for_update=True
        )
        if category is None:
            raise AppValidationError(message="Category not found.", field="category")
    products = get_products_by_ids(product_ids=ids, company_id=company_id, branch_id=branch_id)
    locked = list(products.select_for_update().order_by("pk").values_list("pk", flat=True))
    if len(locked) != len(ids):
        raise AppValidationError(message="A product is not in this branch.", field="product_ids")
    return products.update(category=category, updated_at=Now())
