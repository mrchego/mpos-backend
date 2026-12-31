from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.communication.graphql import types
from lrb.communication.selectors.list_messaging import list_messages, list_templates


@strawberry.type
class CommunicationQuery:
    @strawberry.field
    @require_permission("communication.view_messages")
    def messages(self, info: strawberry.Info, limit: Optional[int] = None, offset: int = 0) -> types.MessagePageType:
        user = get_current_user_or_raise(info)
        items, total = list_messages(company_id=user.company_id, limit=limit, offset=offset)
        return types.MessagePageType(total_count=total, items=[
            types.MessageType(id=m.pk, phone=m.phone, recipient=m.customer.name if m.customer else "",
                              body=m.body, status=m.status, error=m.error, created_at=m.created_at)
            for m in items
        ])

    @strawberry.field
    @require_permission("communication.view_messages")
    def message_templates(self, info: strawberry.Info) -> List[types.MessageTemplateType]:
        user = get_current_user_or_raise(info)
        return [types.MessageTemplateType(id=t.pk, name=t.name, body=t.body)
                for t in list_templates(company_id=user.company_id)]
