from django.db.models.signals import post_delete, post_save

from lrb.core.cache.invalidation import invalidate_policy
from lrb.customers.cache_policies import RECEIVABLES_SUMMARY


def _clear(sender, instance, **kwargs):
    if kwargs.get("raw"):
        return
    company_id = getattr(instance, "company_id", None) or instance.customer.company_id
    invalidate_policy(policy=RECEIVABLES_SUMMARY, company_id=str(company_id))


def connect():
    from lrb.customers.models import CreditEntry, Customer, WalletEntry

    for model in (Customer, CreditEntry, WalletEntry):
        for signal, name in ((post_save, "save"), (post_delete, "delete")):
            signal.connect(_clear, sender=model, weak=False,
                           dispatch_uid=f"customers-summary-{name}-{model.__name__}")
