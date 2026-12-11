from typing import List

import strawberry
import strawberry_django
from strawberry import auto

from lrb.branches.models import Branch
from lrb.branches.selectors.list_branch_members import list_branch_members


@strawberry.type
class BranchUserType:
    id: strawberry.ID
    email: str
    full_name: str


@strawberry_django.type(Branch)
class BranchType:
    id: auto
    name: auto
    code: auto
    phone: auto
    email: auto
    city: auto
    address: auto
    is_primary: auto
    is_active: auto
    created_at: auto
    updated_at: auto

    @strawberry.field
    def members(self, info: strawberry.Info) -> List[BranchUserType]:
        """Assigned staff. Only founders see this list; everyone else gets an empty one."""
        user = info.context.request.user
        if not user.is_authenticated or not user.has_founder_access:
            return []
        if str(user.company_id) != str(self.company_id):
            return []
        return [
            BranchUserType(id=str(u.pk), email=u.email, full_name=u.full_name)
            for u in list_branch_members(branch_id=str(self.pk), company_id=str(self.company_id))
        ]
