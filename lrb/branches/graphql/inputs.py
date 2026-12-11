from typing import List, Optional

import strawberry


@strawberry.input
class CreateBranchInput:
    name: str
    code: str
    phone: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None


@strawberry.input
class UpdateBranchInput:
    branch_id: str
    name: Optional[str] = None
    code: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None


@strawberry.input
class BranchIdInput:
    branch_id: str


@strawberry.input
class SetBranchActiveInput:
    branch_id: str
    is_active: bool


@strawberry.input
class SetBranchMembersInput:
    branch_id: str
    user_ids: List[str]
