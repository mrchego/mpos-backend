from celery import shared_task
from django_tenants.utils import get_tenant_model, tenant_context

from lrb.notifications.services.sync_low_stock import sync_low_stock


@shared_task(name="lrb.notifications.sync_all", ignore_result=True, soft_time_limit=280)
def sync_all_task() -> None:
    for tenant in get_tenant_model().objects.filter(is_active=True).exclude(schema_name="public"):
        with tenant_context(tenant):
            sync_low_stock(company_id=tenant.pk)
