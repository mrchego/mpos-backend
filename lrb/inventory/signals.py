"""Keep the per-branch stock summary fresh the moment stock or a material changes."""
from django.db.models.signals import post_delete, post_save

from lrb.core.cache.invalidation import invalidate_policy
from lrb.inventory.cache_policies import STOCK_SUMMARY


def _clear_branch_stock_summary(sender, instance, **kwargs):
    if kwargs.get("raw") or not instance.company_id or not instance.branch_id:
        return
    invalidate_policy(
        policy=STOCK_SUMMARY,
        company_id=str(instance.company_id),
        params={"branch_id": str(instance.branch_id)},
    )


def connect():
    from lrb.inventory.models import RawMaterial, StockItem

    for model in (StockItem, RawMaterial):
        label = model.__name__.lower()
        post_save.connect(
            _clear_branch_stock_summary, sender=model, weak=False,
            dispatch_uid=f"inventory-stock-summary-save-{label}",
        )
        post_delete.connect(
            _clear_branch_stock_summary, sender=model, weak=False,
            dispatch_uid=f"inventory-stock-summary-delete-{label}",
        )
