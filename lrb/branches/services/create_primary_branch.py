from django.db import transaction

from lrb.branches.models import Branch

PRIMARY_BRANCH_NAME = "Main Branch"
PRIMARY_BRANCH_CODE = "MAIN"


@transaction.atomic
def create_primary_branch(*, company) -> Branch:
    """The branch every company starts with. Idempotent (safe to call twice).

    Must run inside the company's schema (tenant_context). It starts with the company's own
    contact details; the founder can edit them afterwards.
    """
    existing = Branch.objects.filter(company=company, is_primary=True).first()
    if existing:
        return existing
    return Branch.objects.create(
        company=company,
        name=PRIMARY_BRANCH_NAME,
        code=PRIMARY_BRANCH_CODE,
        phone=company.phone,
        email=company.email,
        city=company.city,
        address=company.address,
        is_primary=True,
        is_active=True,
    )
