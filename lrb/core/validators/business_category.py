from lrb.company.models.choices import BusinessCategory
from lrb.core.exceptions import AppValidationError


def validate_business_category(*, value) -> str:
    try:
        return BusinessCategory(value).value
    except ValueError:
        raise AppValidationError(
            message="Choose a valid business category.", field="business_category"
        )
