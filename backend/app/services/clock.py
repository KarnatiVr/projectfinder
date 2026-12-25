from datetime import UTC, datetime


class Clock:
    """The current time, as a dependency so tests can move it."""

    def now(self) -> datetime:
        return datetime.now(UTC)
