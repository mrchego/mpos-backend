import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.recipes.graphql.types import RecipeMutationPayload, SaveRecipeInput
from lrb.recipes.services.delete_recipe import delete_recipe
from lrb.recipes.services.save_recipe import save_recipe


def _save(info, input, *, must_exist):
    current = get_current_user_or_raise(info)
    branch = get_active_branch(info, user=current)
    try:
        save_recipe(
            company=current.company, branch=branch, product_id=input.product_id,
            yield_quantity=input.yield_quantity,
            lines=[{"raw_material_id": l.raw_material_id, "quantity": l.quantity} for l in input.lines],
            must_exist=must_exist,
        )
        return RecipeMutationPayload(success=True)
    except ApplicationError as e:
        return RecipeMutationPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class RecipeMutation:
    @strawberry.mutation
    @require_permission("recipes.add_recipe")
    def create_recipe(self, info: strawberry.Info, input: SaveRecipeInput) -> RecipeMutationPayload:
        return _save(info, input, must_exist=False)

    @strawberry.mutation
    @require_permission("recipes.change_recipe")
    def update_recipe(self, info: strawberry.Info, input: SaveRecipeInput) -> RecipeMutationPayload:
        return _save(info, input, must_exist=True)

    @strawberry.mutation
    @require_permission("recipes.delete_recipe")
    def delete_recipe(self, info: strawberry.Info, recipe_id: strawberry.ID) -> RecipeMutationPayload:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        try:
            delete_recipe(recipe_id=recipe_id, company_id=str(current.company_id), branch_id=str(branch.pk))
            return RecipeMutationPayload(success=True)
        except ApplicationError as e:
            return RecipeMutationPayload(success=False, errors=[format_application_error(e)])