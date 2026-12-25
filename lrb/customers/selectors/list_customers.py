from django.db.models import Sum, Value
from django.db.models.functions import Coalesce

from lrb.core.models.fields import MoneyField
from lrb.core.tenancy import require_company_id
from lrb.customers.models import Customer


def list_customers(*, company_id):
    return Customer.objects.filter(company_id=require_company_id(company_id)).annotate(
        balance=Coalesce(Sum("entries__amount"), Value(0), output_field=MoneyField())
    )
