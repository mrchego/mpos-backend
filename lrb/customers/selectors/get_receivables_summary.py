from collections import defaultdict
from decimal import Decimal

from django.db.models import Sum

from lrb.core.clock.core import local_today
from lrb.core.tenancy import require_company_id
from lrb.core.clock.zones import get_company_timezone
from lrb.customers.ageing import age_balances
from lrb.customers.models import CreditEntry, WalletEntry


def get_receivables_summary(*, company_id: str) -> dict:
    """Cache loader: plain strings in and out."""
    company_id = require_company_id(company_id)
    tz = get_company_timezone(company_id=company_id)
    today = local_today(tz=tz)
    debts, repaid = defaultdict(list), defaultdict(Decimal)
    rows = CreditEntry.objects.filter(customer__company_id=company_id).values_list(
        "customer_id", "amount", "due_date", "created_at")
    for customer_id, amount, due, created in rows.iterator():
        if amount > 0:
            debts[customer_id].append((due or created.astimezone(tz).date(), amount))
        else:
            repaid[customer_id] -= amount
    owed = overdue = Decimal(0)
    debtors = 0
    for customer_id, items in debts.items():
        aged = age_balances(debts=items, repaid=repaid[customer_id], today=today)
        total = sum(aged.values())
        owed += total
        overdue += total - aged["current"]
        debtors += total > 0
    wallet = WalletEntry.objects.filter(customer__company_id=company_id).aggregate(s=Sum("amount"))["s"] or 0
    return {"total_owed": str(owed), "overdue": str(overdue), "debtors": debtors, "wallet_held": str(wallet)}
