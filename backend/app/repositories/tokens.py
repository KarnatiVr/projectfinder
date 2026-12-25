from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select

from app.models import LoginSession, PasswordReset
from app.repositories.base import Repository


class LoginSessionRepository(Repository):
    def add(self, token_hash: str, user_id: UUID, expires_at: datetime) -> None:
        self._session.add(
            LoginSession(token_hash=token_hash, user_id=user_id, expires_at=expires_at)
        )

    def active(self, token_hash: str, now: datetime) -> LoginSession | None:
        return self._session.scalar(
            select(LoginSession).where(
                LoginSession.token_hash == token_hash, LoginSession.expires_at > now
            )
        )

    def delete(self, token_hash: str) -> None:
        self._session.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash))

    def delete_all_for(self, user_id: UUID) -> None:
        self._session.execute(delete(LoginSession).where(LoginSession.user_id == user_id))

    def delete_expired(self, now: datetime) -> None:
        self._session.execute(delete(LoginSession).where(LoginSession.expires_at <= now))


class PasswordResetRepository(Repository):
    def add(self, token_hash: str, user_id: UUID, expires_at: datetime) -> None:
        self._session.add(
            PasswordReset(token_hash=token_hash, user_id=user_id, expires_at=expires_at)
        )

    def take(self, token_hash: str, now: datetime) -> UUID | None:
        """Use up a reset token and return its user. Deleting and reading in one
        statement means a token can't be used twice."""
        return self._session.scalar(
            delete(PasswordReset)
            .where(PasswordReset.token_hash == token_hash, PasswordReset.expires_at > now)
            .returning(PasswordReset.user_id)
        )

    def delete_all_for(self, user_id: UUID) -> None:
        self._session.execute(delete(PasswordReset).where(PasswordReset.user_id == user_id))
