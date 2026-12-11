from __future__ import annotations

from datetime import date, datetime, time, timedelta, tzinfo


def business_date(*, at: datetime, tz: tzinfo, close_time: time) -> date:
    """The business day a moment belongs to.

    A business day ends at `close_time` (company timezone). Anything before it still counts
    for the previous day: with a 02:00 close, 01:30 on the 5th belongs to the 4th.
    With the default 00:00 close this is simply the calendar date.
    """
    local = at.astimezone(tz)
    if local.time() < close_time:
        return local.date() - timedelta(days=1)
    return local.date()
