from collections.abc import Sequence
from uuid import UUID

from app.core.config import Settings
from app.core.errors import AppError, NotFoundError
from app.models import Report, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.user import ReportRequest
from app.services.auth import Email
from app.services.clock import Clock


class SafetyService:
    def __init__(self, uow: UnitOfWork, settings: Settings, clock: Clock) -> None:
        self._uow = uow
        self._settings = settings
        self._clock = clock

    def block(self, user: User, other_id: UUID) -> None:
        self._other(user, other_id)
        self._uow.safety.block(user.id, other_id)
        self._uow.commit()

    def unblock(self, user: User, other_id: UUID) -> None:
        self._uow.safety.unblock(user.id, other_id)
        self._uow.commit()

    def blocked(self, user: User) -> Sequence[User]:
        return self._uow.safety.blocked_by(user.id)

    def report(self, user: User, other_id: UUID, wanted: ReportRequest) -> Email | None:
        """Keep the report, block the person, and return the email for the moderator."""
        other = self._other(user, other_id)
        self._uow.safety.report(
            Report(
                reporter_id=user.id,
                reported_id=other.id,
                reason=wanted.reason,
                details=wanted.details,
                created_at=self._clock.now(),
            )
        )
        self._uow.safety.block(user.id, other.id)
        self._uow.commit()
        if not self._settings.moderator_email:
            return None
        return Email(
            to=self._settings.moderator_email,
            subject=f"Report: {wanted.reason}",
            body=f"{user.name} ({user.id}) reported {other.name} ({other.id}).\n\n"
            f"Reason: {wanted.reason}\n\n{wanted.details}",
        )

    def _other(self, user: User, other_id: UUID) -> User:
        other = self._uow.user(other_id)
        if other is None:
            raise NotFoundError("We can’t find that person.")
        if other.id == user.id:
            raise AppError("That’s you.")
        return other
