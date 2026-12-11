from django.db import IntegrityError, transaction

from lrb.branches.models import Branch
from lrb.branches.services._validation import (
    clean_code,
    clean_email,
    clean_name,
    clean_phone,
)
from lrb.core.exceptions import BusinessRuleViolationError, ErrorCode


def _integrity_to_error(e: IntegrityError):
    text = str(e)
    if "unique_branch_name_per_company" in text:
        return BusinessRuleViolationError(
            message="A branch with this name already exists.", code=ErrorCode.BUSINESS_RULE
        )
    if "unique_branch_code_per_company" in text:
        return BusinessRuleViolationError(
            message="A branch with this code already exists.", code=ErrorCode.BUSINESS_RULE
        )
    return None


@transaction.atomic
def create_branch(*, company, name, code, phone="", email="", city="", address=""):
    try:
        return Branch.objects.create(
            company=company,
            name=clean_name(name),
            code=clean_code(code),
            phone=clean_phone(phone, company=company),
            email=clean_email(email),
            city=(city or "").strip(),
            address=(address or "").strip(),
            is_primary=False,
            is_active=True,
        )
    except IntegrityError as e:
        mapped = _integrity_to_error(e)
        if mapped:
            raise mapped
        raise
