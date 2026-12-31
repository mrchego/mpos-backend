from lrb.core.exceptions import AppValidationError


def clean_category_name(*, name: str) -> str:
    name = " ".join((name or "").split())
    if not 2 <= len(name) <= 80:
        raise AppValidationError(message="Use 2 to 80 characters.", field="name")
    return name
