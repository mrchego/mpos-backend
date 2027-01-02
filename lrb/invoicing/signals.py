from django.db.models.signals import post_delete, post_save

from lrb.core.cache.invalidation import invalidate_policy
from lrb.invoicing.cache_policies import INVOICE_STATS


def _clear(sender, instance, **kwargs):
    if kwargs.get("raw"):
        return
    invoice = getattr(instance, "invoice", instance)  # CreditNote -> its invoice
    invalidate_policy(
        policy=INVOICE_STATS,
        company_id=str(invoice.company_id),
        params={"branch_id": str(invoice.branch_id)},
    )


def connect():
    from lrb.invoicing.models import CreditNote, Invoice

    for model in (Invoice, CreditNote):
        for signal, name in ((post_save, "save"), (post_delete, "delete")):
            signal.connect(_clear, sender=model, weak=False,
                           dispatch_uid=f"invoicing-stats-{name}-{model.__name__}")
