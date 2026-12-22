from typing import Optional

from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterialCategory
from lrb.inventory.services._common import clean_name


@transaction.atomic
def update_raw_material_category(
    *, category_id: str, company_id: str, name: Optional[str] = None,
    description: Optional[str] = None,
):
    company_id = require_company_id(company_id)
    category = (
        RawMaterialCategory.objects.select_for_update()
        .filter(pk=category_id, company_id=company_id)
        .first()
    )
    if category is None:
        raise AppValidationError(message="Category not found.", field="category_id")
    if name is not None:
        category.name = clean_name(name, label="Category name")
    if description is not None:
        category.description = description.strip()
    try:
        category.save()
    except IntegrityError as e:
        if "unique_rm_category_name_per_company" in str(e):
            raise BusinessRuleViolationError(message="A category with this name already exists.")
        raise
    return category
