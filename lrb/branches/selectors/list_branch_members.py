from lrb.accounts.models import User
from lrb.branches.models import BranchAccess
from lrb.core.tenancy import require_company_id


def list_branch_members(*, branch_id: str, company_id: str):
    """Non-founder users explicitly assigned to a branch."""
    company_id = require_company_id(company_id)
    ids = BranchAccess.objects.filter(
        company_id=company_id, branch_id=branch_id
    ).values("user_id")
    return User.objects.filter(company_id=company_id, pk__in=ids).order_by("first_name", "email")


def list_assignable_users(*, company_id: str):
    """Active company users who need an explicit assignment (founders already see all)."""
    company_id = require_company_id(company_id)
    return User.objects.filter(
        company_id=company_id, is_active=True, is_founder=False, is_cofounder=False
    ).order_by("first_name", "email")
