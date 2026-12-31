from lrb.communication.gateway import SmsError, send_sms
from lrb.communication.models import Message, MessageStatus
from lrb.core.tenancy import require_company_id


def deliver_batch(*, company_id: str, batch_id: str) -> None:
    company_id = require_company_id(company_id)
    queued = Message.objects.filter(company_id=company_id, batch_id=batch_id, status=MessageStatus.QUEUED)
    for message in list(queued):
        # Claim the row first, so two workers can never send the same SMS.
        if not queued.filter(pk=message.pk).update(status=MessageStatus.SENDING):
            continue
        try:
            message.provider_id = send_sms(phone=message.phone, body=message.body)
            message.status = MessageStatus.SENT
        except SmsError as exc:
            message.status, message.error = MessageStatus.FAILED, str(exc)[:200]
        message.save(update_fields=["status", "provider_id", "error", "updated_at"])
