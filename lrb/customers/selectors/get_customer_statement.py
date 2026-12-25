from decimal import Decimal

from django.utils import timezone

from lrb.core.clock.core import local_today
from lrb.customers.ageing import age_balances
from lrb.customers.models import Customer


def get_customer_statement(*, customer: Customer, start=None, end=None) -> dict:
    today = local_today()
    end = end or today
    opening = balance = repaid = Decimal(0)
    rows, debts = [], []
    for entry in customer.entries.order_by("created_at", "pk"):
        day = timezone.localtime(entry.created_at).date()
        if entry.amount > 0:
            debts.append((entry.due_date or day, entry.amount))
        else:
            repaid -= entry.amount
        if day > end:
            continue
        balance += entry.amount
        if start and day < start:
            opening = balance
            continue
        rows.append({"id": entry.pk, "date": day, "note": entry.note, "due_date": entry.due_date,
                     "amount": entry.amount, "balance": balance})
    # Ageing is always "as of today", whatever period the rows show.
    return {"opening": opening, "closing": balance, "rows": rows,
            "ageing": age_balances(debts=debts, repaid=repaid, today=today)}
