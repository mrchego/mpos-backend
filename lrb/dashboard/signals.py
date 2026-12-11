"""Keep the per-branch product stats fresh the moment a product changes.

The generic register_model_invalidation() clears ONE key per company. Product stats are now
cached per (company, branch), so the key to clear carries the branch id.
"""
from django.db.models.signals import post_delete, post_save

from lrb.core.cache.invalidation import invalidate_policy
from lrb.dashboard.cache_policies import PRODUCT_STATS


def _clear_branch_product_stats(sender, instance, **kwargs):
    if kwargs.get("raw") or not instance.company_id or not instance.branch_id:
        return
    invalidate_policy(
        policy=PRODUCT_STATS,
        company_id=str(instance.company_id),
        params={"branch_id": str(instance.branch_id)},
    )


def connect():
    from lrb.products.models import Product

    post_save.connect(
        _clear_branch_product_stats, sender=Product, weak=False,
        dispatch_uid="dashboard-product-stats-save",
    )
    post_delete.connect(
        _clear_branch_product_stats, sender=Product, weak=False,
        dispatch_uid="dashboard-product-stats-delete",
    )
