from lrb.customers.selectors.list_customers import list_customers


def get_customer_profile(*, company_id, customer_id):
    return list_customers(company_id=company_id).filter(pk=customer_id).first()
