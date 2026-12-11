import re

from lrb.core.exceptions import AppValidationError
from lrb.core.phone import normalize_phone, resolve_region
from lrb.core.validators.email import validate_email

_CODE = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,19}$")


def clean_name(value: str) -> str:
    name = " ".join((value or "").split())
    if len(name) < 2:
        raise AppValidationError(
            message="Branch name must be at least 2 characters long.", field="name"
        )
    if len(name) > 120:
        raise AppValidationError(message="Branch name is too long.", field="name")
    return name


def clean_code(value: str) -> str:
    code = (value or "").strip().upper()
    if not _CODE.match(code):
        raise AppValidationError(
            message="Branch code must be 2-20 letters, digits or hyphens (e.g. WESTLANDS).",
            field="code",
        )
    return code


def clean_phone(value, *, company) -> str:
    if not value:
        return ""
    return normalize_phone(value=value, region=resolve_region(None, company.country))


def clean_email(value) -> str:
    value = (value or "").strip()
    if value:
        validate_email(value)
    return value
