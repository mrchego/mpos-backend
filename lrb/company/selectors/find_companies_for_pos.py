from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email as django_validate_email

from lrb.company.models.company import Company
from lrb.company.models.lookup_key import CompanyLookupKey
from lrb.company.services.lookup_keys import normalize_email_key
from lrb.core.exceptions import AppValidationError
from lrb.core.tenancy import require_public_schema

MAX_RESULTS = 10


def normalize_lookup_identifier(raw: str) -> tuple[str, str]:
    """Email today. Phone numbers plug in here later as ("phone", e164) with no other change."""
    value = (raw or "").strip()
    if "@" not in value:
        raise AppValidationError("Enter the owner's email address.", field="identifier")
    value = normalize_email_key(value)
    try:
        django_validate_email(value)
    except ValidationError:
        raise AppValidationError("Enter the owner's email address.", field="identifier")
    return CompanyLookupKey.Kind.EMAIL, value


def find_companies_for_pos(*, identifier: str) -> list[Company]:
    require_public_schema()
    kind, value = normalize_lookup_identifier(identifier)
    ids = CompanyLookupKey.objects.filter(kind=kind, value=value).values("company_id")
    return list(Company.objects.filter(pk__in=ids, is_active=True).order_by("name")[:MAX_RESULTS])


def pos_app_url(*, company: Company) -> str:
    return settings.FRONTEND_URL_TEMPLATE.format(slug=company.slug).rstrip("/") + "/pos"
