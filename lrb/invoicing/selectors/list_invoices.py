from django.db.models import OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.models.fields import MoneyField
from lrb.core.tenancy import require_company_id
from lrb.invoicing.models import CreditNote, Invoice


def list_invoices(*, company_id, branch_id, status: str = "", search: str = ""):
    credits = CreditNote.objects.filter(invoice=OuterRef("pk")).order_by().values("invoice")
    qs = (
        Invoice.objects.filter(
            company_id=require_company_id(company_id), branch_id=require_branch_id(branch_id)
        )
        .select_related("customer")
        .annotate(credited=Coalesce(
            Subquery(credits.annotate(s=Sum("amount")).values("s")), Value(0), output_field=MoneyField()
        ))
    )
    if status:
        qs = qs.filter(status=status)
    if search:
        match = Q(customer__name__icontains=search) | Q(customer__phone__icontains=search)
        digits = search.upper().removeprefix("INV-")
        if digits.isdecimal() and len(digits) < 10:
            match |= Q(number=int(digits))
        qs = qs.filter(match)
    return qs.order_by("-created_at", "pk")
