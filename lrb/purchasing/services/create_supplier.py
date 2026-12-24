from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError
from lrb.core.phone import CONTACT, normalize_phone, resolve_region
from lrb.core.validators.email import validate_email
from lrb.core.validators.tax_identifier import validate_tax_identifier
from lrb.purchasing.models import Supplier


def _text(value: str, *, field: str, limit: int) -> str:
    value = (value or "").strip()
    if len(value) > limit:
        raise AppValidationError(message=f"Keep this under {limit} characters.", field=field)
    return value


def clean_supplier(
    *, company, name: str, phone: str = "", email: str = "", location: str = "",
    tax_identifier: str = "", payment_terms: str = "", comments: str = "",
) -> dict:
    name = _text(name, field="name", limit=255)
    if len(name) < 2:
        raise AppValidationError(message="Enter the supplier's name.", field="name")

    phone = (phone or "").strip()
    if phone:
        region = resolve_region(None, company.country)
        phone = normalize_phone(value=phone, region=region, policy=CONTACT)

    email = _text(email, field="email", limit=254).lower()
    if email:
        try:
            validate_email(email)
        except ValidationError:
            raise AppValidationError(message="Enter a valid email address.", field="email")

    return {
        "name": name, "phone": phone, "email": email,
        "location": _text(location, field="location", limit=255),
        "tax_identifier": validate_tax_identifier(value=tax_identifier),
        "payment_terms": _text(payment_terms, field="payment_terms", limit=500),
        "comments": _text(comments, field="comments", limit=1000),
    }


@transaction.atomic
def create_supplier(*, company, **data) -> Supplier:
    try:
        return Supplier.objects.create(company=company, **clean_supplier(company=company, **data))
    except IntegrityError:
        raise AppValidationError(message="That supplier already exists.", field="name")


@transaction.atomic
def update_supplier(*, company, supplier_id: str, **data) -> Supplier:
    supplier = Supplier.objects.select_for_update().filter(pk=supplier_id, company=company).first()
    if supplier is None:
        raise AppValidationError(message="Supplier not found.", field="supplier")
    for key, value in clean_supplier(company=company, **data).items():
        setattr(supplier, key, value)
    try:
        supplier.save()
    except IntegrityError:
        raise AppValidationError(message="That supplier already exists.", field="name")
    return supplier


@transaction.atomic
def delete_supplier(*, company, supplier_id: str) -> None:
    supplier = Supplier.objects.select_for_update().filter(pk=supplier_id, company=company).first()
    if supplier is None:
        raise AppValidationError(message="Supplier not found.", field="supplier")
    if supplier.purchases.exists():
        raise AppValidationError(message="This supplier has purchases, so it cannot be deleted.", field="supplier")
    supplier.delete()
