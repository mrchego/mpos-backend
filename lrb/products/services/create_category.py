from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError
from lrb.products.models import ProductCategory
from lrb.products.services.category_name import clean_category_name


@transaction.atomic
def create_category(*, company, branch, name: str) -> ProductCategory:
    if str(branch.company_id) != str(company.pk) or not branch.is_active:
        raise AppValidationError(message="Choose an active branch of this company.", field="branch")
    name = clean_category_name(name=name)
    try:
        return ProductCategory.objects.create(company=company, branch=branch, name=name)
    except IntegrityError:
        raise AppValidationError(message="That category already exists.", field="name")
