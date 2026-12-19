from __future__ import annotations

from django.db import transaction
from django.db.models import Q
from django_tenants.utils import get_public_schema_name, schema_context, tenant_context

from lrb.company.models.lookup_key import CompanyLookupKey


def normalize_email_key(email: str) -> str:
    return (email or "").strip().lower()


def sync_company_lookup_keys(*, company) -> None:
    """Make the company's email keys equal: its own email + every active founder/co-founder.
    Safe from any schema, and idempotent. Call it whenever a founder is created, changes email,
    is promoted/demoted, or is deactivated."""
    from lrb.accounts.models import User

    with tenant_context(company):
        wanted = {
            normalize_email_key(e)
            for e in User.objects.filter(company_id=company.pk, is_active=True)
            .filter(Q(is_founder=True) | Q(is_cofounder=True))
            .values_list("email", flat=True)
        }
    wanted.add(normalize_email_key(company.email))
    wanted.discard("")

    with schema_context(get_public_schema_name()), transaction.atomic():
        have = set(
            CompanyLookupKey.objects.filter(company=company, kind=CompanyLookupKey.Kind.EMAIL).values_list(
                "value", flat=True
            )
        )
        CompanyLookupKey.objects.filter(
            company=company, kind=CompanyLookupKey.Kind.EMAIL, value__in=have - wanted
        ).delete()
        CompanyLookupKey.objects.bulk_create(
            [CompanyLookupKey(company=company, kind=CompanyLookupKey.Kind.EMAIL, value=v) for v in wanted - have]
        )
