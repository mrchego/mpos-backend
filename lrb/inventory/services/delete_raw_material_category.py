from django.db import transaction
from django.db.models import ProtectedError

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterialCategory


@transaction.atomic
def delete_raw_material_category(*, category_id: str, company_id: str) -> bool:
    company_id = require_company_id(company_id)
    category = RawMaterialCategory.objects.filter(pk=category_id, company_id=company_id).first()
    if category is None:
        raise AppValidationError(message="Category not found.", field="category_id")
    try:
        category.delete()
    except ProtectedError:
        raise BusinessRuleViolationError(
            message="This category still has raw materials. Move them first."
        )
    return True
