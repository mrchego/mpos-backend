from typing import List

import strawberry

from lrb.company.models.choices import BusinessCategory


@strawberry.type
class BusinessCategoryChoice:
    value: str
    label: str


def business_category_choices() -> List[BusinessCategoryChoice]:
    return [BusinessCategoryChoice(value=v, label=str(label)) for v, label in BusinessCategory.choices]
