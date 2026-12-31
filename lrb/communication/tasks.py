from celery import shared_task
from django_tenants.utils import get_tenant_model, tenant_context

from lrb.communication.services.deliver_batch import deliver_batch


@shared_task(name="lrb.communication.send_batch", ignore_result=True, soft_time_limit=280)
def send_batch_task(*, company_id: str, batch_id: str) -> None:
    tenant = get_tenant_model().objects.filter(pk=company_id).first()
    if tenant is None or not tenant.is_active:
        return
    with tenant_context(tenant):
        deliver_batch(company_id=company_id, batch_id=batch_id)
