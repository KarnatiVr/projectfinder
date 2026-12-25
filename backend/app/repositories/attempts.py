from datetime import datetime

from sqlalchemy import delete, func, select

from app.models import Attempt
from app.repositories.base import Repository


class AttemptRepository(Repository):
    def add(self, key: str, now: datetime) -> None:
        self._session.add(Attempt(key=key, made_at=now))
        self._session.flush()

    def count_since(self, key: str, since: datetime) -> int:
        query = select(func.count()).where(Attempt.key == key, Attempt.made_at > since)
        return self._session.scalar(query) or 0

    def clear(self, key: str) -> None:
        self._session.execute(delete(Attempt).where(Attempt.key == key))

    def delete_before(self, moment: datetime) -> None:
        self._session.execute(delete(Attempt).where(Attempt.made_at <= moment))
