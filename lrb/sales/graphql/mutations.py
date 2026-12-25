from dataclasses import asdict
from typing import List

import strawberry

from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.core.exceptions import AppPermissionDeniedError, ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.pos.guards import get_pos_context
from lrb.pos.services.acting import resolve_served_by
from lrb.sales.graphql.mappers import order_type
from lrb.sales.graphql.types import (
    AddOrderLinesInput,
    CancelOrderLineInput,
    CreateOrderInput,
    MethodAmountInput,
    SalesPayload,
    TakePaymentInput,
)
from lrb.sales.services.kitchen import advance_order
from lrb.sales.services.orders import add_lines, cancel_line, create_order
from lrb.sales.services.payments import take_payment
from lrb.sales.services.shifts import close_shift, open_shift


def _has(user, codename: str) -> bool:
    return user_has_permission(user=user, codename=codename)


def _require(user, codename: str) -> None:
    if not _has(user, codename):
        raise AppPermissionDeniedError(f"Missing permission: {codename}")


def _actor(info, ctx, token, codename: str):
    """The waiter this action is recorded under, who must hold `codename` themselves."""
    actor = resolve_served_by(
        request=info.context.request, operator=ctx.user, device=ctx.device, acting_token=token
    )
    _require(actor, codename)
    return actor


def _run(action) -> SalesPayload:
    # Errors are returned (with their code, e.g. ACTING_PIN_REQUIRED), never raised.
    try:
        result = action()
    except ApplicationError as e:
        return SalesPayload(success=False, errors=[format_application_error(e)])
    order, viewer_id = result if result else (None, None)
    return SalesPayload(success=True, order=order_type(order, viewer_id=viewer_id) if order else None)


@strawberry.type
class SalesMutation:
    @strawberry.mutation
    def pos_create_order(self, info: strawberry.Info, input: CreateOrderInput) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            actor = _actor(info, ctx, input.acting_token, "pos.sell")
            order = create_order(
                company=ctx.user.company, branch=ctx.device.branch, served_by=actor, operator=ctx.user,
                request_id=input.request_id, kind=input.kind, label=input.label,
                lines=[asdict(l) for l in input.lines],
            )
            return order, actor.pk

        return _run(action)

    @strawberry.mutation
    def pos_add_order_lines(self, info: strawberry.Info, input: AddOrderLinesInput) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            actor = _actor(info, ctx, input.acting_token, "pos.sell")
            order = add_lines(
                company_id=ctx.user.company_id, branch_id=ctx.branch_id, order_id=input.order_id,
                actor=actor, request_id=input.request_id, lines=[asdict(l) for l in input.lines],
                manage_all=_has(actor, "sales.manage_all_tabs"),
            )
            return order, actor.pk

        return _run(action)

    @strawberry.mutation
    def pos_cancel_order_line(self, info: strawberry.Info, input: CancelOrderLineInput) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            actor = _actor(info, ctx, input.acting_token, "pos.sell")
            order = cancel_line(
                company_id=ctx.user.company_id, branch_id=ctx.branch_id, line_id=input.line_id,
                actor=actor, reason=input.reason, can_void=_has(actor, "sales.void_order"),
                manage_all=_has(actor, "sales.manage_all_tabs"),
            )
            return order, actor.pk

        return _run(action)

    @strawberry.mutation
    def pos_take_payment(self, info: strawberry.Info, input: TakePaymentInput) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            actor = _actor(info, ctx, input.acting_token, "pos.take_payment")
            order = take_payment(
                company_id=ctx.user.company_id, branch_id=ctx.branch_id, order_id=input.order_id,
                received_by=actor, request_id=input.request_id, method=input.method,
                amount=input.amount, reference=input.reference,
            )
            return order, actor.pk

        return _run(action)

    @strawberry.mutation
    def pos_advance_order(
        self, info: strawberry.Info, order_id: strawberry.ID, from_status: str
    ) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            # Cooking steps belong to the kitchen; carrying the plate out belongs to the floor.
            _require(ctx.user, "pos.sell" if from_status == "ready" else "pos.view_kitchen")
            advance_order(
                company_id=ctx.user.company_id, branch_id=ctx.branch_id,
                order_id=order_id, from_status=from_status,
            )

        return _run(action)

    @strawberry.mutation
    def pos_open_shift(self, info: strawberry.Info, amounts: List[MethodAmountInput]) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            _require(ctx.user, "pos.manage_shift")
            open_shift(
                company=ctx.user.company, branch=ctx.device.branch, user=ctx.user,
                amounts=[asdict(a) for a in amounts],
            )

        return _run(action)

    @strawberry.mutation
    def pos_close_shift(
        self, info: strawberry.Info, shift_id: strawberry.ID,
        counted: List[MethodAmountInput], note: str = "",
    ) -> SalesPayload:
        def action():
            ctx = get_pos_context(info)
            _require(ctx.user, "pos.manage_shift")
            close_shift(
                company_id=ctx.user.company_id, branch_id=ctx.branch_id, shift_id=shift_id, user=ctx.user,
                counted=[asdict(a) for a in counted], note=note,
                close_any=_has(ctx.user, "sales.close_any_shift"),
            )

        return _run(action)
