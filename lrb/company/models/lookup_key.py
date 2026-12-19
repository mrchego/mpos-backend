from django.db import models

from lrb.core.models.base import BaseModel


class CompanyLookupKey(BaseModel):
    """PUBLIC schema. Lets the POS find a company from a founder's email (later: phone)
    without searching every company's private schema. Written by sync_company_lookup_keys."""

    class Kind(models.TextChoices):
        EMAIL = "email", "Email"
        PHONE = "phone", "Phone"

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="lookup_keys")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    value = models.CharField(max_length=255)  # normalised: emails lower-cased

    class Meta:
        constraints = [
            # Not unique on (kind, value): one person may found two businesses.
            models.UniqueConstraint(fields=["company", "kind", "value"], name="unique_lookup_key_per_company"),
        ]
        indexes = [models.Index(fields=["kind", "value"])]
