from django.db.models import Sum

from lrb.customers.models import Customer, WalletEntry


def get_wallet_balance(*, customer: Customer):
    return customer.wallet_entries.aggregate(s=Sum("amount"))["s"] or 0


def get_wallet_entry(*, customer: Customer, request_id) -> WalletEntry | None:
    return customer.wallet_entries.filter(request_id=request_id).first()


def list_wallet_entries(*, customer: Customer):
    return customer.wallet_entries.all()
