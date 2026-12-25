from dataclasses import dataclass
from datetime import timedelta

from app.core.errors import TooManyAttemptsError
from app.core.security import hash_token
from app.repositories.unit_of_work import UnitOfWork
from app.services.clock import Clock


@dataclass(frozen=True)
class Limit:
    action: str
    max_attempts: int


class RateLimiter:
    WINDOW = timedelta(minutes=15)

    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self._uow = uow
        self._clock = clock

    def hit(self, limit: Limit, subject: str) -> None:
        """Count one attempt, and refuse it when there were too many."""
        now, key = self._clock.now(), self._key(limit, subject)
        self._uow.attempts.delete_before(now - self.WINDOW)
        self._uow.attempts.add(key, now)
        count = self._uow.attempts.count_since(key, now - self.WINDOW)
        self._uow.commit()  # the attempt counts even if what follows fails
        if count > limit.max_attempts:
            raise TooManyAttemptsError("Too many attempts. Wait 15 minutes and try again.")

    def clear(self, limit: Limit, subject: str) -> None:
        self._uow.attempts.clear(self._key(limit, subject))

    @staticmethod
    def _key(limit: Limit, subject: str) -> str:
        return hash_token(f"{limit.action}:{subject}")  # no emails or addresses at rest
