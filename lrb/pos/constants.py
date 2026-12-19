"""Every POS number and key lives here, once."""
from django.conf import settings

# --- PINs -------------------------------------------------------------------
PIN_MIN_LENGTH = 5
PIN_MAX_LENGTH = 6
MAX_FAILED_PIN_ATTEMPTS = 5          # wrong PINs in a row before the waiter is locked
PIN_LOCK_SECONDS = 5 * 60

# --- Device pairing ---------------------------------------------------------
PAIRING_CODE_LENGTH = 8
# No 0/O, 1/I/L: a code is read off one screen and typed on another.
PAIRING_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
PAIRING_CODE_TTL_SECONDS = 10 * 60
DEVICE_COOKIE_MAX_AGE = 365 * 24 * 3600

# --- Sessions ---------------------------------------------------------------
SURFACE_KEY = "surface"
SURFACE_POS = "pos"
SURFACE_BACKOFFICE = "backoffice"
SESSION_DEVICE_KEY = "pos_device_id"
SESSION_BRANCH_KEY = "pos_branch_id"
POS_SESSION_SECONDS = 12 * 3600      # absolute; the screen also locks itself when idle

# --- Shared terminal ("acting as") -----------------------------------------
ACTING_TTL_SECONDS = 90


def device_cookie_name() -> str:
    """`__Host-` needs Secure + no Domain + Path=/, so it only exists in production
    (the same rule your session cookie follows)."""
    return "__Host-pos_device" if getattr(settings, "SESSION_COOKIE_SECURE", False) else "pos_device"
