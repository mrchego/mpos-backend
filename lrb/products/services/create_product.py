from django.db import IntegrityError, transaction

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import (
    AppValidationError,
    BusinessRuleViolationError,
    ErrorCode,
)
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.products.models import Product


@transaction.atomic
def create_product(*, company, branch, name, sku, price, is_active=True):
    require_branch_id(getattr(branch, "pk", None))
    if str(branch.company_id) != str(company.pk) or not branch.is_active:
        raise AppValidationError(message="Choose an active branch of this company.", field="branch")

    name = name.strip()
    sku = sku.strip()
    if len(name) < 2:
        raise AppValidationError(
            message="Product name must be at least 2 characters long.", field="name"
        )

    if not sku:
        raise AppValidationError(message="SKU is required.", field="sku")

    currency = get_company_currency(company_id=company.pk, lock=True).code
    price = validate_money_amount(amount=price, currency=currency, field="price")

    try:
        return Product.objects.create(
            company=company,
            branch=branch,
            name=name,
            sku=sku,
            price=price,
            is_active=is_active,
        )
    except IntegrityError as e:
        if "unique_product_sku_per_branch" in str(e):
            raise BusinessRuleViolationError(
                message="A product with this SKU already exists in this branch.",
                code=ErrorCode.BUSINESS_RULE,
            )
        raise
