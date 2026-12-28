from django.conf import settings
from django.db import models
from django.db.models import Q

from lrb.core.models.base import BaseModel
from lrb.core.models.fields import MoneyField


class ExpenseCategory(models.TextChoices):
    RENT = "rent", "Rent"
    SALARIES = "salaries", "Salaries"
    UTILITIES = "utilities", "Utilities"
    FUEL = "fuel", "Charcoal and gas"
    TRANSPORT = "transport", "Transport"
    REPAIRS = "repairs", "Repairs"
    OTHER = "other", "Other"


def _fk(to, **kwargs):
    return models.ForeignKey(to, on_delete=models.PROTECT, related_name="+", **kwargs)


class CostCenter(BaseModel):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="cost_centers")
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["company", "name"], name="unique_cost_center")]


class ExpenseBase(BaseModel):
    company = _fk("company.Company")
    branch = _fk("branches.Branch")
    cost_center = _fk(CostCenter, null=True, blank=True)
    category = models.CharField(max_length=12, choices=ExpenseCategory.choices)
    description = models.CharField(max_length=200)
    amount = MoneyField()

    class Meta:
        abstract = True


class Expense(ExpenseBase):
    """Never edited or deleted. A mistake is voided."""

    method = models.CharField(max_length=10)
    spent_on = models.DateField()
    shift = _fk("sales.Shift", null=True, blank=True)  # set only when paid from the till
    created_by = _fk(settings.AUTH_USER_MODEL)
    request_id = models.UUIDField()
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = _fk(settings.AUTH_USER_MODEL, null=True, blank=True)
    void_reason = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        ordering = ["-spent_on", "-created_at"]
        indexes = [models.Index(fields=["branch", "spent_on"], name="expense_branch_day_idx")]
        constraints = [
            models.UniqueConstraint(fields=["company", "request_id"], name="unique_expense_request"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="expense_amount_gt_0"),
        ]


class RecurringExpense(ExpenseBase):
    """A monthly bill. Nothing is posted until someone confirms it was paid."""

    next_due = models.DateField()
    day_of_month = models.PositiveSmallIntegerField()  # stops 31 Jan -> 28 Feb -> 28 Mar drift
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["next_due"]
