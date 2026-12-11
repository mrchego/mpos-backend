import io
from datetime import time

from django.conf import settings
from django.core.management import call_command
from django_tenants.utils import tenant_context
from django.db import transaction, IntegrityError
from lrb.branches.services.create_primary_branch import create_primary_branch
from lrb.company.models.choices import BusinessCategory
from lrb.company.models.company import Company
from lrb.company.models.settings import CompanySettings
from lrb.company.models.domain import Domain
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError, ErrorCode
from lrb.core.tenancy import require_public_schema
from lrb.core.phone import normalize_phone, resolve_region
from lrb.core.validators.business_category import validate_business_category
from lrb.core.validators.clock_time import validate_clock_time
from lrb.core.validators.profit_margin import validate_profit_margin
from lrb.core.validators.tax_identifier import validate_tax_identifier
from lrb.core.validators.validate_company_email_unique import (
    validate_company_email_unique,
)
from lrb.core.validators.validate_company_name import validate_company_name
from lrb.core.validators.tenant_slug import schema_name_for, validate_tenant_slug


@transaction.atomic
def create_company(
    *,
    name,
    slug,
    email,
    phone,
    country,
    city,
    address,
    logo_light=None,
    logo_dark=None,
    business_category=BusinessCategory.OTHERS.value,
    tax_identifier="",
    profit_margin_percent=0,
    business_day_close_time=None,
    report_delivery_time=None,
):
    require_public_schema()
    validate_company_name(value=name)
    phone = normalize_phone(value=phone, region=resolve_region(country))
    validate_company_email_unique(value=email)
    slug = validate_tenant_slug(value=slug)
    if Company.objects.filter(slug=slug).exists():
        raise AppValidationError(message="This workspace address is taken.", field="slug")

    # Validate every business-profile value BEFORE the schema is created: building a schema
    # is the expensive step, so bad input must fail first.
    business_category = validate_business_category(value=business_category)
    tax_identifier = validate_tax_identifier(value=tax_identifier)
    profit_margin_percent = validate_profit_margin(value=profit_margin_percent)
    business_day_close_time = validate_clock_time(
        value=business_day_close_time or time(0, 0), field="business_day_close_time"
    )
    report_delivery_time = validate_clock_time(
        value=report_delivery_time or time(0, 0), field="report_delivery_time"
    )

    try:
        company = Company.objects.create(
            schema_name=schema_name_for(slug=slug), slug=slug, name=name,
            logo_light=logo_light, logo_dark=logo_dark, email=email, phone=phone,
            country=country, city=city, address=address, is_active=True,
        )
    except IntegrityError:
        raise BusinessRuleViolationError(
            message="A company with this email or address already exists.",
            code=ErrorCode.COMPANY_ALREADY_EXISTS,
        )

    CompanySettings.objects.create(
        company=company,
        business_category=business_category,
        tax_identifier=tax_identifier,
        profit_margin_percent=profit_margin_percent,
        business_day_close_time=business_day_close_time,
        report_delivery_time=report_delivery_time,
    )
    Domain.objects.create(
        tenant=company, domain=f"{slug}.{settings.TENANT_BASE_DOMAIN}", is_primary=True
    )
    company.create_schema(check_if_exists=True)  # CREATE SCHEMA + tenant migrations
    with tenant_context(company):
        call_command("sync_permissions", stdout=io.StringIO())  # this schema's catalogue
        # Every company starts with exactly one branch, so branch-scoped data always has a home.
        create_primary_branch(company=company)
    return company
