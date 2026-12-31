from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.products.selectors.get_category import get_category


@transaction.atomic
def delete_category(*, category_id: str, company_id: str, branch_id: str) -> None:
    category = get_category(
        category_id=category_id, company_id=company_id, branch_id=branch_id, for_update=True
    )
    if category is None:
        raise AppValidationError(message="Category not found.", field="category")
    if category.products.exists():
        raise AppValidationError(
            message="Move its products out before deleting this category.", field="category"
        )
    category.delete()
