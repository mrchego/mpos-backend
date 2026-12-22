from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.recipes.selectors.list_recipes import recipes_for_branch


@transaction.atomic
def delete_recipe(*, recipe_id: str, company_id: str, branch_id: str) -> bool:
    recipe = recipes_for_branch(company_id=company_id, branch_id=branch_id).filter(pk=recipe_id).first()
    if recipe is None:
        raise AppValidationError(message="Recipe not found.", field="recipe_id")
    recipe.delete()
    return True
