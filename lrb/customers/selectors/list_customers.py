from django.db.models import OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from lrb.core.models.fields import MoneyField
from lrb.core.tenancy import require_company_id
from lrb.customers.models import CreditEntry, Customer, WalletEntry


def _total(model):
    rows = model.objects.filter(customer=OuterRef("pk")).order_by().values("customer")
    return Coalesce(Subquery(rows.annotate(s=Sum("amount")).values("s")), Value(0), output_field=MoneyField())


def list_customers(*, company_id, search: str = "", owing_only: bool = False):
    # Subqueries, not two joins: joining both ledgers would multiply the sums.
    qs = Customer.objects.filter(company_id=require_company_id(company_id)).annotate(
        balance=_total(CreditEntry), wallet_balance=_total(WalletEntry)
    )
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(phone__icontains=search))
    if owing_only:
        qs = qs.filter(balance__gt=0)
    return qs.order_by("name", "pk")
