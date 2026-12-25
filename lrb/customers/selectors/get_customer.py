from lrb.core.tenancy import require_company_id
from lrb.customers.models import Customer


def get_customer_for_update(*, company_id, customer_id) -> Customer | None:
    """Locks the row. Call only inside a transaction."""
    return (
        Customer.objects.select_for_update()
        .filter(pk=customer_id, company_id=require_company_id(company_id))
        .first()
    )
