from django.db import IntegrityError, transaction

from lrb.branches.selectors.get_branch import get_branch
from lrb.branches.services._validation import (
    clean_code,
    clean_email,
    clean_name,
    clean_phone,
)
from lrb.branches.services.create_branch import _integrity_to_error
from lrb.core.exceptions import ApplicationError, ErrorCode


@transaction.atomic
def update_branch(
    *, branch_id, company, name=None, code=None, phone=None, email=None, city=None, address=None
):
    branch = get_branch(branch_id=branch_id, company_id=company.pk, for_update=True)
    if not branch:
        raise ApplicationError(message="Branch not found.", code=ErrorCode.VALIDATION_ERROR)

    if name is not None:
        branch.name = clean_name(name)
    if code is not None:
        branch.code = clean_code(code)
    if phone is not None:
        branch.phone = clean_phone(phone, company=company)
    if email is not None:
        branch.email = clean_email(email)
    if city is not None:
        branch.city = city.strip()
    if address is not None:
        branch.address = address.strip()

    try:
        branch.save()
    except IntegrityError as e:
        mapped = _integrity_to_error(e)
        if mapped:
            raise mapped
        raise
    return branch
