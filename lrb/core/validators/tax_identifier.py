import re

from lrb.core.exceptions import AppValidationError

# Letters, digits, space, dot, slash, hyphen. Covers KRA PINs (A123456789Z), VAT/TIN formats.
_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9 ./-]{0,49}$")


def validate_tax_identifier(*, value) -> str:
    """Normalised tax identifier (upper-case, trimmed). Empty string means 'not set'."""
    cleaned = " ".join((value or "").split()).upper()
    if not cleaned:
        return ""
    if not _PATTERN.match(cleaned):
        raise AppValidationError(
            message="Tax identifier may contain only letters, digits, spaces, '.', '/' and '-' (max 50).",
            field="tax_identifier",
        )
    return cleaned
