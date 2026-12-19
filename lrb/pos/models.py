from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone

from lrb.core.models.base import BaseModel


class PosDevice(BaseModel):
    """One paired tablet or phone. The browser holds a random secret in an HttpOnly cookie;
    only its keyed hash is stored here, so a database leak yields no usable device."""

    class Mode(models.TextChoices):
        STATION = "station", "Shared terminal"
        PERSONAL = "personal", "Personal phone"

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="pos_devices")
    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="pos_devices")
    name = models.CharField(max_length=80)
    mode = models.CharField(max_length=10, choices=Mode.choices)
    # Personal phones may be locked to one waiter. Stations never are.
    assigned_user = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.CASCADE, related_name="pos_devices"
    )
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    paired_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    last_seen_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["company", "revoked_at"])]
        constraints = [
            models.CheckConstraint(
                condition=~Q(mode="station", assigned_user__isnull=False),
                name="pos_station_has_no_assigned_user",
            )
        ]

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None

    # PosDevice.clean()
    def clean(self):
        if self.branch_id and str(self.branch.company_id) != str(self.company_id):
            raise ValidationError("A device's branch must belong to its company.")
        if self.assigned_user_id and str(self.assigned_user.company_id) != str(self.company_id):
            raise ValidationError("A device can only be assigned to a user of its company.")
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_mode_display()})"


class PosPairingCode(BaseModel):
    """Short-lived, single-use code a manager reads out to pair a new device."""

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="pos_pairing_codes")
    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=80)
    mode = models.CharField(max_length=10, choices=PosDevice.Mode.choices)
    assigned_user = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    code_hash = models.CharField(max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    device = models.OneToOneField(PosDevice, null=True, blank=True, on_delete=models.SET_NULL, related_name="pairing_code")

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_usable(self) -> bool:
        return self.used_at is None and timezone.now() < self.expires_at


class PosCredential(BaseModel):
    """A waiter's name + PIN. Separate from the password on purpose: a PIN is short, so it is
    only ever accepted on a paired device, and never opens the back office."""

    company = models.ForeignKey("company.Company", on_delete=models.CASCADE, related_name="pos_credentials")
    user = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="pos_credential")
    handle = models.CharField(max_length=40)  # the name typed at sign-in, stored lower-case
    pin_hash = models.CharField(max_length=255)
    pin_set_at = models.DateTimeField(default=timezone.now)
    must_change_pin = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["handle"]
        constraints = [
            models.UniqueConstraint(Lower("handle"), "company", name="unique_pos_handle_per_company"),
        ]

    @property
    def is_locked(self) -> bool:
        return self.locked_until is not None and self.locked_until > timezone.now()

    # PosCredential.clean()
    def clean(self):
        if self.user_id and str(self.user.company_id) != str(self.company_id):
            raise ValidationError("A credential's user must belong to its company.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.handle
