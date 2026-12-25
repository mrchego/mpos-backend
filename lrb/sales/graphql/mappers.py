from lrb.sales.graphql.types import OrderLineType, OrderType, ShiftAmountType, ShiftType
from lrb.sales.models import PaymentMethod


def _name(user) -> str:
    return f"{user.first_name} {user.last_name}".strip()


def order_type(order, *, viewer_id=None) -> OrderType:
    return OrderType(
        id=order.pk, number=order.number, kind=order.kind, label=order.label, status=order.status,
        total=order.total, paid=order.paid, waiter=_name(order.served_by),
        mine=order.served_by_id == viewer_id, created_at=order.created_at,
        lines=[
            OrderLineType(
                id=l.pk, name=l.name, quantity=l.quantity, unit_price=l.unit_price,
                total=l.total, status=l.status, note=l.note,
            )
            for l in order.lines.all()
        ],
    )


def shift_type(shift) -> ShiftType:
    order = list(PaymentMethod.values)
    return ShiftType(
        id=shift.pk, number=shift.number, opened_by=_name(shift.opened_by), opened_at=shift.opened_at,
        closed_by=_name(shift.closed_by) if shift.closed_by else None, closed_at=shift.closed_at,
        note=shift.note,
        amounts=[
            ShiftAmountType(method=a.method, opening=a.opening, expected=a.expected, counted=a.counted)
            for a in sorted(shift.amounts.all(), key=lambda a: order.index(a.method))
        ],
    )
