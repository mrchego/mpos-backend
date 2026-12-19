import re

from lrb.core.exceptions import AppValidationError
from lrb.pos.constants import PIN_MAX_LENGTH, PIN_MIN_LENGTH

_HANDLE_RE = re.compile(r"^[a-z][a-z0-9._-]{1,39}$")


def normalize_handle(raw: str) -> str:
    handle = (raw or "").strip().lower()
    if not _HANDLE_RE.match(handle):
        raise AppValidationError(
            "Use 2-40 letters or numbers, starting with a letter. Dots, dashes and underscores are fine.",
            field="handle",
        )
    return handle


def _is_sequence(pin: str) -> bool:
    steps = {int(b) - int(a) for a, b in zip(pin, pin[1:])}
    return steps == {1} or steps == {-1}


def validate_pin(pin: str) -> str:
    if not isinstance(pin, str) or not pin.isascii() or not pin.isdigit():
        raise AppValidationError("A PIN is digits only.", field="pin")
    if not PIN_MIN_LENGTH <= len(pin) <= PIN_MAX_LENGTH:
        raise AppValidationError(
            f"A PIN is {PIN_MIN_LENGTH} to {PIN_MAX_LENGTH} digits.", field="pin"
        )
    if len(set(pin)) == 1 or _is_sequence(pin):
        raise AppValidationError("Choose a PIN that is not a repeat or a run like 12345.", field="pin")
    return pin
