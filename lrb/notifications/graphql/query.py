from typing import Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.pagination import paginate_queryset
from lrb.notifications.graphql import types
from lrb.notifications.selectors.visible_notifications import visible_notifications


@strawberry.type
class NotificationQuery:
    @strawberry.field
    @require_permission("notifications.view_notification")
    def notifications(
        self, info: strawberry.Info, limit: Optional[int] = None, offset: int = 0
    ) -> types.NotificationPageType:
        user = get_current_user_or_raise(info)
        qs = visible_notifications(
            company_id=user.company_id, branch_id=get_active_branch(info, user=user).pk, user=user
        )
        items, total = paginate_queryset(qs, limit=limit, offset=offset)
        return types.NotificationPageType(
            total_count=total,
            unread_count=qs.filter(is_read=False).count(),
            items=[
                types.NotificationType(id=n.pk, title=n.title, body=n.body, href=n.href,
                                       is_read=n.is_read, created_at=n.created_at)
                for n in items
            ],
        )
