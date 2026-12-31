from lrb.communication.models import Message, MessageTemplate
from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id


def list_messages(*, company_id, limit=None, offset=0):
    company_id = require_company_id(company_id)
    qs = Message.objects.filter(company_id=company_id).select_related("customer")
    return paginate_queryset(qs, limit=limit, offset=offset)


def list_templates(*, company_id):
    return MessageTemplate.objects.filter(company_id=require_company_id(company_id), is_active=True)
