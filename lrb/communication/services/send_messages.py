from django.db import transaction

from lrb.communication.models import Message
from lrb.core.exceptions import AppValidationError
from lrb.core.phone import MOBILE, normalize_phone, resolve_region
from lrb.core.tenancy import require_company_id
from lrb.customers.selectors.list_customers import list_customers

AUDIENCES = ("number", "all", "owing")
MAX_RECIPIENTS = 500
MAX_BODY = 480


def _render(*, body: str, name: str, business: str) -> str:
    # Plain replace, never str.format(): user text must not reach Python attributes.
    return body.replace("{name}", name).replace("{business}", business)[:640]


@transaction.atomic
def send_messages(*, company, user, body: str, audience: str, batch_id, phone: str = "") -> int:
    company_id = require_company_id(company.pk)
    body = (body or "").strip()
    if not body or len(body) > MAX_BODY:
        raise AppValidationError(message=f"Write a message of 1 to {MAX_BODY} characters.", field="body")
    if audience not in AUDIENCES:
        raise AppValidationError(message="Choose who to send to.", field="audience")

    existing = Message.objects.filter(company_id=company_id, batch_id=batch_id).count()
    if existing:
        return existing

    if audience == "number":
        number = normalize_phone(value=phone, region=resolve_region(company.country), policy=MOBILE)
        recipients = [(None, number, "")]
    else:
        customers = list_customers(company_id=company_id, owing_only=audience == "owing").filter(is_active=True)
        recipients = [(c.pk, c.phone, c.name) for c in customers[: MAX_RECIPIENTS + 1]]
    if not recipients:
        raise AppValidationError(message="Nobody matches that choice.", field="audience")
    if len(recipients) > MAX_RECIPIENTS:
        raise AppValidationError(message=f"One send is limited to {MAX_RECIPIENTS} people.", field="audience")

    Message.objects.bulk_create([
        Message(company_id=company_id, customer_id=customer_id, phone=number,
                body=_render(body=body, name=name, business=company.name),
                batch_id=batch_id, created_by=user)
        for customer_id, number, name in recipients
    ])

    from lrb.communication.tasks import send_batch_task

    transaction.on_commit(lambda: send_batch_task.delay(company_id=company_id, batch_id=str(batch_id)))
    return len(recipients)
