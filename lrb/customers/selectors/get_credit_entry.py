from lrb.customers.models import CreditEntry, Customer


def get_credit_entry(*, customer: Customer, request_id) -> CreditEntry | None:
    return customer.entries.filter(request_id=request_id).first()
