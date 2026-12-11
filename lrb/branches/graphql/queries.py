from typing import List

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_founder
from lrb.branches.graphql.types import BranchType, BranchUserType
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.branches.selectors.list_branch_members import list_assignable_users
from lrb.branches.selectors.list_branches import list_branches
from lrb.branches.selectors.list_user_branches import list_user_branches


@strawberry.type
class BranchQuery:
    @strawberry.field
    def my_branches(self, info: strawberry.Info) -> List[BranchType]:
        """Branches the signed-in user may switch between (drives the branch switcher)."""
        current = get_current_user_or_raise(info)
        return list(list_user_branches(user=current))

    @strawberry.field
    def active_branch(self, info: strawberry.Info) -> BranchType:
        """The branch this request is currently working in (after X-Branch-Id is validated)."""
        current = get_current_user_or_raise(info)
        return get_active_branch(info, user=current)

    @strawberry.field
    @require_founder()
    def branches(self, info: strawberry.Info) -> List[BranchType]:
        """Every branch, including deactivated ones. Founder management screen."""
        current = get_current_user_or_raise(info)
        return list(list_branches(company_id=str(current.company_id)))

    @strawberry.field
    @require_founder()
    def branch_assignable_users(self, info: strawberry.Info) -> List[BranchUserType]:
        current = get_current_user_or_raise(info)
        return [
            BranchUserType(id=str(u.pk), email=u.email, full_name=u.full_name)
            for u in list_assignable_users(company_id=str(current.company_id))
        ]
