from lrb.core.tenancy import require_company_id
from lrb.customers.models import Customer


def get_customer_by_phone(*, company_id, phone: str) -> Customer | None:
    return Customer.objects.filter(company_id=require_company_id(company_id), phone=phone).first()
