from types import TracebackType
from typing import Self
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import User
from app.repositories.attempts import AttemptRepository
from app.repositories.projects import (
    ProjectRepository,
    RequestRepository,
    ReviewRepository,
    WorkspaceRepository,
)
from app.repositories.tokens import LoginSessionRepository, PasswordResetRepository
from app.repositories.users import NotificationRepository, SafetyRepository, UserRepository


class UnitOfWork:
    """All repositories sharing one transaction.

    A service does its work, then calls `commit()` once. Anything not committed is rolled back.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self.users = UserRepository(session)
        self.sessions = LoginSessionRepository(session)
        self.resets = PasswordResetRepository(session)
        self.projects = ProjectRepository(session)
        self.requests = RequestRepository(session)
        self.reviews = ReviewRepository(session)
        self.workspace = WorkspaceRepository(session)
        self.notifications = NotificationRepository(session)
        self.safety = SafetyRepository(session)
        self.attempts = AttemptRepository(session)

    def user(self, user_id: UUID) -> User | None:
        return self._session.get(User, user_id)

    def flush(self, otherwise: str) -> None:
        """Send changes now. If the database refuses because someone else got there first,
        people see `otherwise`."""
        try:
            self._session.flush()
        except IntegrityError as error:
            self._session.rollback()
            raise ConflictError(otherwise) from error

    def commit(self) -> None:
        self._session.commit()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._session.close()  # rolls back whatever wasn't committed
