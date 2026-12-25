from django.db.models import Sum

from lrb.customers.models import Customer


def get_customer_balance(*, customer: Customer):
    return customer.entries.aggregate(s=Sum("amount"))["s"] or 0
