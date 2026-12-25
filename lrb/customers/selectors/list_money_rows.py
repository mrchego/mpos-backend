from lrb.core.tenancy import require_company_id
from lrb.customers.models import CreditEntry, Customer


def list_customers_for_update(*, company_id):
    return Customer.objects.select_for_update().filter(company_id=require_company_id(company_id))


def list_credit_entries(*, customer: Customer):
    return customer.entries.all()
