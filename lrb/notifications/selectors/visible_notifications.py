from django.db.models import Exists, OuterRef

from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.tenancy import require_company_id
from lrb.notifications.models import Notification, NotificationRead


def visible_notifications(*, company_id, branch_id, user):
    qs = Notification.objects.filter(
        company_id=require_company_id(company_id),
        branch_id=require_branch_id(branch_id),
        resolved_at__isnull=True,
    )
    codes = qs.order_by().values_list("permission", flat=True).distinct()
    allowed = [code for code in codes if user_has_permission(user=user, codename=code)]
    read = NotificationRead.objects.filter(notification=OuterRef("pk"), user=user)
    return qs.filter(permission__in=allowed).annotate(is_read=Exists(read))
