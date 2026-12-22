from typing import Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.recipes.graphql.types import RecipeConnection, RecipeType
from lrb.recipes.selectors.list_recipes import list_recipes


@strawberry.type
class RecipeQuery:
    @strawberry.field
    @require_permission("recipes.view_recipe")
    def recipes(
        self, info: strawberry.Info, search: Optional[str] = None,
        limit: Optional[int] = None, offset: int = 0,
    ) -> RecipeConnection:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        items, total = list_recipes(
            company_id=str(current.company_id), branch_id=str(branch.pk),
            search=search, limit=limit, offset=offset,
        )
        return RecipeConnection(items=[RecipeType.from_model(r) for r in items], total_count=total)
