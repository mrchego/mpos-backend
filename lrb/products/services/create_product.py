from django.db import IntegrityError, transaction

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import (
    AppValidationError,
)
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.products.models import Product
from lrb.products.services.product_fields import clean_barcode, clean_image, clean_tax_class
from lrb.products.services.unique_errors import raise_unique_violation


@transaction.atomic
def create_product(
    *, company, branch, name, sku, price, is_active=True, barcode="", tax_class=None, image=None
):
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

    barcode = clean_barcode(barcode)
    tax_class = clean_tax_class(tax_class)
    if image is not None:
        image = clean_image(image)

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
            barcode=barcode,
            tax_class=tax_class,
            image=image,
        )
    except IntegrityError as e:
        raise_unique_violation(e)
