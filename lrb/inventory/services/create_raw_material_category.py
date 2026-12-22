from django.db import IntegrityError, transaction

from lrb.core.exceptions import BusinessRuleViolationError
from lrb.inventory.models import RawMaterialCategory
from lrb.inventory.services._common import clean_name


@transaction.atomic
def create_raw_material_category(*, company, name: str, description: str = ""):
    name = clean_name(name, label="Category name")
    try:
        return RawMaterialCategory.objects.create(
            company=company, name=name, description=(description or "").strip()
        )
    except IntegrityError as e:
        if "unique_rm_category_name_per_company" in str(e):
            raise BusinessRuleViolationError(message="A category with this name already exists.")
        raise
