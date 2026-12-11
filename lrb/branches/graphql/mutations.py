import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_founder
from lrb.branches.graphql.inputs import (
    BranchIdInput,
    CreateBranchInput,
    SetBranchActiveInput,
    SetBranchMembersInput,
    UpdateBranchInput,
)
from lrb.branches.graphql.payloads import BranchMutationPayload
from lrb.branches.services.create_branch import create_branch as create_branch_action
from lrb.branches.services.set_branch_active import (
    set_branch_active as set_branch_active_action,
)
from lrb.branches.services.set_branch_members import (
    set_branch_members as set_branch_members_action,
)
from lrb.branches.services.set_primary_branch import (
    set_primary_branch as set_primary_branch_action,
)
from lrb.branches.services.update_branch import update_branch as update_branch_action
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error


def _fail(e: ApplicationError) -> BranchMutationPayload:
    return BranchMutationPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class BranchMutation:
    @strawberry.mutation
    @require_founder()
    def create_branch(
        self, info: strawberry.Info, input: CreateBranchInput
    ) -> BranchMutationPayload:
        current = get_current_user_or_raise(info)
        try:
            branch = create_branch_action(
                company=current.company,
                name=input.name,
                code=input.code,
                phone=input.phone or "",
                email=input.email or "",
                city=input.city or "",
                address=input.address or "",
            )
            return BranchMutationPayload(success=True, branch=branch)
        except ApplicationError as e:
            return _fail(e)

    @strawberry.mutation
    @require_founder()
    def update_branch(
        self, info: strawberry.Info, input: UpdateBranchInput
    ) -> BranchMutationPayload:
        current = get_current_user_or_raise(info)
        try:
            branch = update_branch_action(
                branch_id=input.branch_id,
                company=current.company,
                name=input.name,
                code=input.code,
                phone=input.phone,
                email=input.email,
                city=input.city,
                address=input.address,
            )
            return BranchMutationPayload(success=True, branch=branch)
        except ApplicationError as e:
            return _fail(e)

    @strawberry.mutation
    @require_founder()
    def set_branch_active(
        self, info: strawberry.Info, input: SetBranchActiveInput
    ) -> BranchMutationPayload:
        current = get_current_user_or_raise(info)
        try:
            branch = set_branch_active_action(
                branch_id=input.branch_id,
                company_id=str(current.company_id),
                is_active=input.is_active,
            )
            return BranchMutationPayload(success=True, branch=branch)
        except ApplicationError as e:
            return _fail(e)

    @strawberry.mutation
    @require_founder()
    def set_primary_branch(
        self, info: strawberry.Info, input: BranchIdInput
    ) -> BranchMutationPayload:
        current = get_current_user_or_raise(info)
        try:
            branch = set_primary_branch_action(
                branch_id=input.branch_id, company_id=str(current.company_id)
            )
            return BranchMutationPayload(success=True, branch=branch)
        except ApplicationError as e:
            return _fail(e)

    @strawberry.mutation
    @require_founder()
    def set_branch_members(
        self, info: strawberry.Info, input: SetBranchMembersInput
    ) -> BranchMutationPayload:
        current = get_current_user_or_raise(info)
        try:
            branch = set_branch_members_action(
                branch_id=input.branch_id,
                company_id=str(current.company_id),
                user_ids=input.user_ids,
            )
            return BranchMutationPayload(success=True, branch=branch)
        except ApplicationError as e:
            return _fail(e)
