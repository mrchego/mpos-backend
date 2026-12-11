from datetime import time
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from lrb.company.models.choices import BusinessCategory
from lrb.company.models.company import Company
from lrb.core.models.base import BaseModel


class CompanySettings(BaseModel):
    company = models.OneToOneField(
        Company, on_delete=models.CASCADE, related_name="settings"
    )
    timezone = models.CharField(max_length=50, default="UTC")
    currency = models.CharField(max_length=10, default="KES")
    language = models.CharField(max_length=10, default="en")
    date_format = models.CharField(max_length=20, default="YYYY-MM-DD")
    theme = models.CharField(max_length=20, default="light")
    brand_color = models.CharField(max_length=7, blank=True, default="")
    appearance = models.JSONField(default=dict, blank=True)

    # --- business profile -------------------------------------------------
    business_category = models.CharField(
        max_length=40,
        choices=BusinessCategory.choices,
        default=BusinessCategory.OTHERS,
    )
    # Free text on purpose: KRA PIN, VAT number, TIN... differ per country.
    tax_identifier = models.CharField(max_length=50, blank=True, default="")
    # Target profit margin of the business, in percent (0-100, two decimals).
    profit_margin_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    # Cut-off of the business day in the company's timezone. Moments BEFORE this time still
    # belong to the previous business day (a bar closing at 02:00 books 01:30 to yesterday).
    # 00:00 = the plain calendar day.
    business_day_close_time = models.TimeField(default=time(0, 0))
    # Time of day (company timezone) when scheduled reports are sent.
    report_delivery_time = models.TimeField(default=time(0, 0))

    class Meta:
        ordering = ["company__name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(profit_margin_percent__gte=0)
                & models.Q(profit_margin_percent__lte=100),
                name="company_settings_margin_0_to_100",
            ),
        ]

    def __str__(self):
        return f"{self.company.name} Settings"
