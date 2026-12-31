from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError
from lrb.products.selectors.get_category import get_category
from lrb.products.services.category_name import clean_category_name


@transaction.atomic
def update_category(*, category_id: str, company_id: str, branch_id: str, name: str):
    category = get_category(
        category_id=category_id, company_id=company_id, branch_id=branch_id, for_update=True
    )
    if category is None:
        raise AppValidationError(message="Category not found.", field="category")
    category.name = clean_category_name(name=name)
    try:
        category.save(update_fields=["name", "updated_at"])
    except IntegrityError:
        raise AppValidationError(message="That category already exists.", field="name")
    return category
