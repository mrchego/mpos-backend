from django.db import IntegrityError, transaction

from lrb.communication.models import MessageTemplate
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.core.tenancy import require_company_id


@transaction.atomic
def save_template(*, company_id, name: str, body: str, template_id=None, is_active: bool = True) -> MessageTemplate:
    company_id = require_company_id(company_id)
    name, body = (name or "").strip(), (body or "").strip()
    if not 2 <= len(name) <= 80:
        raise AppValidationError(message="Name must be 2 to 80 characters.", field="name")
    if not 1 <= len(body) <= 480:
        raise AppValidationError(message="Message must be 1 to 480 characters.", field="body")
    template = MessageTemplate(company_id=company_id)
    if template_id:
        template = MessageTemplate.objects.select_for_update().filter(pk=template_id, company_id=company_id).first()
        if template is None:
            raise AppValidationError(message="Template not found.", field="template_id")
    template.name, template.body, template.is_active = name, body, is_active
    try:
        with transaction.atomic():
            template.save()
    except IntegrityError:
        raise BusinessRuleViolationError(message="A template with this name already exists.")
    return template
