from django.db.models import F, Q, Sum

from lrb.purchasing.models import Purchase, Supplier


def list_suppliers(*, company_id: str, branch_id: str):
    """Balances are for the active branch, the same scope as the invoices shown."""
    return Supplier.objects.filter(company_id=company_id).annotate(
        balance=Sum(
            F("purchases__total") - F("purchases__paid"),
            filter=Q(purchases__branch_id=branch_id),
            default=0,
        )
    )


def list_purchases(*, company_id: str, branch_id: str):
    return Purchase.objects.filter(company_id=company_id, branch_id=branch_id).select_related("supplier")
