from typing import List, Optional

import strawberry


@strawberry.input
class PairPosDeviceInput:
    code: str


@strawberry.input
class PosLoginInput:
    handle: str
    pin: str


@strawberry.input
class VerifyActingPinInput:
    handle: str
    pin: str


@strawberry.input
class ChangePosPinInput:
    current_pin: str
    new_pin: str


@strawberry.input
class CreatePosPairingCodeInput:
    name: str
    mode: str  # "station" | "personal"
    branch_id: strawberry.ID
    assigned_user_id: Optional[strawberry.ID] = None


@strawberry.input
class CreateWaiterInput:
    first_name: str
    last_name: str
    handle: str
    pin: str
    phone: Optional[str] = None
    role_id: Optional[strawberry.ID] = None
    permission_codenames: Optional[List[str]] = None
    branch_ids: Optional[List[strawberry.ID]] = None


@strawberry.input
class ResetPosPinInput:
    user_id: strawberry.ID
    new_pin: str


@strawberry.input
class SetPosAccessActiveInput:
    user_id: strawberry.ID
    is_active: bool
