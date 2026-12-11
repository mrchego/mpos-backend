from lrb.branches.models import Branch, BranchAccess
from lrb.core.tenancy import require_company_id


def list_user_branches(*, user):
    """ACTIVE branches this user may work in.

    Founders and co-founders get every active branch of their company; everyone else gets
    only the branches they were assigned. Always scoped to the user's own company.
    """
    company_id = require_company_id(user.company_id)
    qs = Branch.objects.filter(company_id=company_id, is_active=True)
    if user.has_founder_access:
        return qs.order_by("-is_primary", "name")
    allowed = BranchAccess.objects.filter(
        company_id=company_id, user_id=user.pk
    ).values("branch_id")
    return qs.filter(pk__in=allowed).order_by("-is_primary", "name")
