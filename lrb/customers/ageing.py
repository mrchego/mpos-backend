"""Pure ageing maths. Repayments settle the oldest due debt first."""
from datetime import date
from decimal import Decimal

BUCKETS = ("current", "days_1_30", "days_31_60", "days_61_90", "days_over_90")


def age_balances(*, debts: list[tuple[date, Decimal]], repaid: Decimal, today: date) -> dict[str, Decimal]:
    """debts = [(due_date, amount)]; repaid is a positive total."""
    result = {name: Decimal(0) for name in BUCKETS}
    for due, amount in sorted(debts, key=lambda d: d[0]):
        used = min(repaid, amount)
        repaid -= used
        left = amount - used
        if not left:
            continue
        late = (today - due).days
        index = 0 if late <= 0 else 1 if late <= 30 else 2 if late <= 60 else 3 if late <= 90 else 4
        result[BUCKETS[index]] += left
    return result
