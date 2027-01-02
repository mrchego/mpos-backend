from lrb.core.tenancy import require_company_id
from lrb.customers.models import Customer


def get_billable_customer(*, company_id, customer_id) -> Customer | None:
    return Customer.objects.filter(
        pk=customer_id, company_id=require_company_id(company_id), is_active=True
    ).first()


def list_billable_customers(*, company_id, search: str = ""):
    qs = Customer.objects.filter(company_id=require_company_id(company_id), is_active=True)
    if search:
        qs = qs.filter(name__icontains=search)
    return qs.order_by("name", "pk")
