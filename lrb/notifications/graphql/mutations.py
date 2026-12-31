import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.notifications.graphql.inputs import MarkReadInput
from lrb.notifications.graphql.payload import NotificationPayload
from lrb.notifications.services.mark_read import mark_read


@strawberry.type
class NotificationMutation:
    @strawberry.mutation
    @require_permission("notifications.view_notification")
    def mark_notifications_read(self, info: strawberry.Info, input: MarkReadInput) -> NotificationPayload:
        user = get_current_user_or_raise(info)
        try:
            mark_read(company_id=user.company_id, branch_id=get_active_branch(info, user=user).pk,
                      user=user, notification_id=input.notification_id)
        except ApplicationError as e:
            return NotificationPayload(success=False, errors=[format_application_error(e)])
        return NotificationPayload(success=True)
