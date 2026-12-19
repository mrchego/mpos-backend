import strawberry
from django.contrib.auth import login as django_login, logout as django_logout

from lrb.authorization.decorators import require_permission
from lrb.core.exceptions import ApplicationError, ErrorCode
from lrb.core.graphql.errors import format_application_error
from lrb.core.graphql.payloads import SimpleMutationPayload
from lrb.core.tenancy import get_current_tenant
from lrb.pos.constants import ACTING_TTL_SECONDS, DEVICE_COOKIE_MAX_AGE, device_cookie_name
from lrb.pos.graphql.inputs import (
    ChangePosPinInput,
    CreatePosPairingCodeInput,
    CreateWaiterInput,
    PairPosDeviceInput,
    PosLoginInput,
    ResetPosPinInput,
    SetPosAccessActiveInput,
    VerifyActingPinInput,
)
from lrb.pos.graphql.mappers import device_status, full_name, pos_session, waiter_row
from lrb.pos.graphql.payloads import (
    PairPosDevicePayload,
    PosActingPayload,
    PosLoginPayload,
    PosPairingCodePayload,
    PosWaiterPayload,
)
from lrb.pos.graphql.types import PosActingApprovalType, PosPairingCodeType
from lrb.pos.guards import get_pos_context
from lrb.pos.selectors.pos import get_device_from_request
from lrb.pos.services.acting import verify_acting_pin
from lrb.pos.services.credentials import (
    change_own_pin,
    create_waiter,
    reset_pos_pin,
    set_pos_access_active,
    unlock_pos_credential,
)
from lrb.pos.services.devices import create_pairing_code, pair_device, revoke_device
from lrb.pos.services.login import pos_login
from lrb.pos.services.session import begin_pos_session


def _fail(payload_cls, e: ApplicationError):
    return payload_cls(success=False, errors=[format_application_error(e)])


@strawberry.type
class PosMutation:
    # ---- the paired browser -----------------------------------------------------------------
    @strawberry.mutation
    def pair_pos_device(self, info: strawberry.Info, input: PairPosDeviceInput) -> PairPosDevicePayload:
        try:
            tenant = get_current_tenant()
            device, token = pair_device(code=input.code, company_id=tenant.pk)
            request = info.context.request
            info.context.response.set_cookie(
                device_cookie_name(),
                token,
                max_age=DEVICE_COOKIE_MAX_AGE,
                httponly=True,  # page scripts can never read the device secret
                secure=request.is_secure(),
                samesite="Lax",
                path="/",
            )
            return PairPosDevicePayload(success=True, status=device_status(device))
        except ApplicationError as e:
            return _fail(PairPosDevicePayload, e)

    @strawberry.mutation
    def pos_login(self, info: strawberry.Info, input: PosLoginInput) -> PosLoginPayload:
        try:
            request = info.context.request
            device = get_device_from_request(request)
            if device is None:
                raise ApplicationError(
                    message="This device isn't paired. Ask a manager for a pairing code.",
                    code=ErrorCode.DEVICE_NOT_PAIRED,
                )
            cred = pos_login(device=device, handle=input.handle, pin=input.pin)
            django_login(request, cred.user)
            begin_pos_session(session=request.session, device=device)
            return PosLoginPayload(success=True, session=pos_session(user=cred.user, device=device))
        except ApplicationError as e:
            return _fail(PosLoginPayload, e)

    @strawberry.mutation
    def pos_logout(self, info: strawberry.Info) -> SimpleMutationPayload:
        # Only the session ends. The device stays paired, so the next waiter can sign in.
        django_logout(info.context.request)
        return SimpleMutationPayload(success=True)

    @strawberry.mutation
    def verify_acting_pin(self, info: strawberry.Info, input: VerifyActingPinInput) -> PosActingPayload:
        try:
            ctx = get_pos_context(info)
            token, waiter = verify_acting_pin(
                session_key=info.context.request.session.session_key or "",
                operator=ctx.user,
                device=ctx.device,
                handle=input.handle,
                pin=input.pin,
            )
            return PosActingPayload(
                success=True,
                approval=PosActingApprovalType(
                    token=token, waiter_name=full_name(waiter), expires_in_seconds=ACTING_TTL_SECONDS
                ),
            )
        except ApplicationError as e:
            return _fail(PosActingPayload, e)

    @strawberry.mutation
    def change_pos_pin(self, info: strawberry.Info, input: ChangePosPinInput) -> PosLoginPayload:
        try:
            ctx = get_pos_context(info)
            change_own_pin(user=ctx.user, current_pin=input.current_pin, new_pin=input.new_pin)
            return PosLoginPayload(success=True, session=pos_session(user=ctx.user, device=ctx.device))
        except ApplicationError as e:
            return _fail(PosLoginPayload, e)

    # ---- back office ------------------------------------------------------------------------
    @strawberry.mutation
    @require_permission("pos.manage_devices")
    def create_pos_pairing_code(self, info: strawberry.Info, input: CreatePosPairingCodeInput) -> PosPairingCodePayload:
        try:
            user = info.context.request.user
            record, code = create_pairing_code(
                company_id=user.company_id,
                created_by=user,
                branch_id=input.branch_id,
                name=input.name,
                mode=input.mode,
                assigned_user_id=input.assigned_user_id,
            )
            return PosPairingCodePayload(
                success=True,
                pairing=PosPairingCodeType(code=code, expires_at=record.expires_at, name=record.name, mode=record.mode),
            )
        except ApplicationError as e:
            return _fail(PosPairingCodePayload, e)

    @strawberry.mutation
    @require_permission("pos.manage_devices")
    def revoke_pos_device(self, info: strawberry.Info, device_id: strawberry.ID) -> SimpleMutationPayload:
        try:
            revoke_device(device_id=device_id, company_id=info.context.request.user.company_id)
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return _fail(SimpleMutationPayload, e)

    @strawberry.mutation
    @require_permission("pos.manage_waitstaff")
    def create_waiter(self, info: strawberry.Info, input: CreateWaiterInput) -> PosWaiterPayload:
        try:
            actor = info.context.request.user
            cred = create_waiter(
                actor=actor,
                company_id=actor.company_id,
                first_name=input.first_name,
                last_name=input.last_name,
                handle=input.handle,
                pin=input.pin,
                phone=input.phone,
                role_id=input.role_id,
                permission_codenames=input.permission_codenames or [],
                branch_ids=input.branch_ids,
            )
            return PosWaiterPayload(success=True, waiter=waiter_row(cred))
        except ApplicationError as e:
            return _fail(PosWaiterPayload, e)

    @strawberry.mutation
    @require_permission("pos.manage_waitstaff")
    def reset_pos_pin(self, info: strawberry.Info, input: ResetPosPinInput) -> PosWaiterPayload:
        try:
            cred = reset_pos_pin(
                user_id=input.user_id, company_id=info.context.request.user.company_id, new_pin=input.new_pin
            )
            return PosWaiterPayload(success=True, waiter=waiter_row(cred))
        except ApplicationError as e:
            return _fail(PosWaiterPayload, e)

    @strawberry.mutation
    @require_permission("pos.manage_waitstaff")
    def unlock_pos_credential(self, info: strawberry.Info, user_id: strawberry.ID) -> PosWaiterPayload:
        try:
            cred = unlock_pos_credential(user_id=user_id, company_id=info.context.request.user.company_id)
            return PosWaiterPayload(success=True, waiter=waiter_row(cred))
        except ApplicationError as e:
            return _fail(PosWaiterPayload, e)

    @strawberry.mutation
    @require_permission("pos.manage_waitstaff")
    def set_pos_access_active(self, info: strawberry.Info, input: SetPosAccessActiveInput) -> PosWaiterPayload:
        try:
            cred = set_pos_access_active(
                user_id=input.user_id, company_id=info.context.request.user.company_id, is_active=input.is_active
            )
            return PosWaiterPayload(success=True, waiter=waiter_row(cred))
        except ApplicationError as e:
            return _fail(PosWaiterPayload, e)
