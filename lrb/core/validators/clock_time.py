from datetime import time

from lrb.core.exceptions import AppValidationError


def validate_clock_time(*, value, field: str) -> time:
    """A time of day at minute precision (seconds are dropped; the UI only offers HH:MM)."""
    if not isinstance(value, time):
        raise AppValidationError(message="Enter a valid time (HH:MM).", field=field)
    return value.replace(second=0, microsecond=0, tzinfo=None)
