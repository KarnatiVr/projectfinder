"""Weekly check-ins. They are how a team notices early that somebody has gone quiet."""

from collections.abc import Collection
from datetime import datetime, timedelta

WEEK = timedelta(days=7)
TRIAL = timedelta(days=7)
MISSES_BEFORE_QUIET = 2


def current_week(joined_at: datetime, now: datetime) -> int:
    """Weeks count from the day somebody joined, starting at 0."""
    return max(0, (now - joined_at) // WEEK)


def missed_in_a_row(joined_at: datetime, now: datetime, weeks_done: Collection[int]) -> int:
    """How many finished weeks, counting back from last week, have no check-in.
    The current week never counts: there is still time."""
    week = current_week(joined_at, now)
    if week in weeks_done:
        return 0
    missed = 0
    while week > 0 and week - 1 not in weeks_done:
        week -= 1
        missed += 1
    return missed


def is_quiet(joined_at: datetime, now: datetime, weeks_done: Collection[int]) -> bool:
    return missed_in_a_row(joined_at, now, weeks_done) >= MISSES_BEFORE_QUIET


def is_on_trial(joined_at: datetime, now: datetime) -> bool:
    return now < joined_at + TRIAL
