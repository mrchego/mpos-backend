from datetime import date

from lrb.core.clock.ranges import DateRange
from lrb.core.exceptions import AppValidationError

MAX_DAYS = 366


def require_period(*, date_range: DateRange | None) -> dict[str, str]:
    """A report must be bounded, or one request could scan years of sales."""
    if date_range is None or not date_range.start or not date_range.end:
        raise AppValidationError(message="Choose a start and an end date.", field="date_range")
    if (date_range.end - date_range.start).days >= MAX_DAYS:
        raise AppValidationError(message="Choose a period of one year or less.", field="date_range")
    return {"start": date_range.start.isoformat(), "end": date_range.end.isoformat()}


def parse_period(*, start: str, end: str) -> DateRange:
    return DateRange(date.fromisoformat(start), date.fromisoformat(end))
