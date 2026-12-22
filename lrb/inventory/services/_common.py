"""Small checks shared by the inventory services. Not a public API."""
from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import AppValidationError


def require_active_branch_of_company(*, company, branch):
    require_branch_id(getattr(branch, "pk", None))
    if str(branch.company_id) != str(company.pk) or not branch.is_active:
        raise AppValidationError(message="Choose an active branch of this company.", field="branch")


def clean_name(value: str, *, field: str = "name", label: str = "Name") -> str:
    value = (value or "").strip()
    if len(value) < 2:
        raise AppValidationError(message=f"{label} must be at least 2 characters long.", field=field)
    return value


def raise_friendly_raw_material_integrity_error(error) -> None:
    """Turn the DB's unique-violation into a readable rule. Re-raises anything else.

    Postgres names the constraint; SQLite (used by some test setups) names the columns.
    """
    from lrb.core.exceptions import BusinessRuleViolationError

    text = str(error)
    if "unique_raw_material_code_per_branch" in text or "rawmaterial.code" in text:
        raise BusinessRuleViolationError(
            message="A raw material with this code already exists in this branch."
        )
    if "unique_raw_material_name_per_branch" in text or "index 'unique_raw_material_name" in text:
        raise BusinessRuleViolationError(
            message="A raw material with this name already exists in this branch."
        )
    raise error
