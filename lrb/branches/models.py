from django.db import models
from django.db.models.functions import Lower

from lrb.core.models.base import BaseModel
from lrb.core.validators.phone import validate_phone_number


class Branch(BaseModel):
    """One physical (or logical) outlet of a company.

    Lives in the company's own schema. Every piece of operational data (products today,
    orders/stock/sales tomorrow) carries a `branch` FK, so a branch never sees another
    branch's rows. The primary branch is created with the company and cannot be deactivated.
    """

    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="branches"
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20)  # short label for receipts/reports, e.g. "MAIN"
    phone = models.CharField(
        max_length=20, blank=True, default="", validators=[validate_phone_number]
    )
    email = models.EmailField(blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    address = models.TextField(blank=True, default="")
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_primary", "name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"), "company", name="unique_branch_name_per_company"
            ),
            models.UniqueConstraint(
                fields=["company", "code"], name="unique_branch_code_per_company"
            ),
            # At most one primary branch per company ...
            models.UniqueConstraint(
                fields=["company"],
                condition=models.Q(is_primary=True),
                name="one_primary_branch_per_company",
            ),
            # ... and it can never be switched off.
            models.CheckConstraint(
                condition=~models.Q(is_primary=True, is_active=False),
                name="primary_branch_must_be_active",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class BranchAccess(BaseModel):
    """Which branches a non-founder user may work in. Founders / co-founders need no rows:
    they can enter every active branch."""

    company = models.ForeignKey(
        "company.Company", on_delete=models.CASCADE, related_name="branch_access"
    )
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="access")
    user = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="branch_access"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "user"], name="unique_branch_access_per_user"
            )
        ]
        indexes = [models.Index(fields=["user"])]

    def __str__(self):
        return f"{self.user_id} -> {self.branch_id}"
