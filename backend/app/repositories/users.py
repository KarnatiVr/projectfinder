from collections.abc import Sequence
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from app.models import Block, Notification, Report, User
from app.repositories.base import Repository


class UserRepository(Repository):
    def by_email(self, email: str) -> User | None:
        return self._session.scalar(select(User).where(User.email == email))

    def by_github_id(self, github_id: int) -> User | None:
        return self._session.scalar(select(User).where(User.github_id == github_id))

    def create(self, *, email: str, password_hash: str | None, name: str) -> User | None:
        """Add a user, or return None if the email is taken. One statement, so two
        sign-ups at the same moment can't both succeed."""
        statement = (
            insert(User)
            .values(
                id=uuid4(),
                email=email,
                password_hash=password_hash,
                name=name,
                mobile="",
                status="",
                city="",
                about="",
                starting_level="Beginner",
                hours_per_week=0,
                days=[],
                languages=[],
                interests=[],
                github_login="",
                is_mentor=False,
            )
            .on_conflict_do_nothing(index_elements=[User.email])
            .returning(User)
        )
        return self._session.scalar(statement)

    def mentors(self) -> Sequence[User]:
        return self._session.scalars(select(User).where(User.is_mentor)).all()


class NotificationRepository(Repository):
    def add(self, *, user_id: UUID, text: str, path: str, now: datetime) -> None:
        self._session.add(Notification(user_id=user_id, text=text, path=path, created_at=now))

    def latest(self, user_id: UUID, limit: int = 30) -> Sequence[Notification]:
        query = select(Notification).where(Notification.user_id == user_id)
        return self._session.scalars(
            query.order_by(Notification.created_at.desc()).limit(limit)
        ).all()

    def unread(self, user_id: UUID) -> int:
        query = select(func.count()).where(
            Notification.user_id == user_id, Notification.read_at.is_(None)
        )
        return self._session.scalar(query) or 0

    def read_all(self, user_id: UUID, now: datetime) -> None:
        self._session.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=now)
        )


class SafetyRepository(Repository):
    def block(self, user_id: UUID, blocked_id: UUID) -> None:
        self._session.execute(
            insert(Block).values(user_id=user_id, blocked_id=blocked_id).on_conflict_do_nothing()
        )

    def unblock(self, user_id: UUID, blocked_id: UUID) -> None:
        self._session.execute(
            delete(Block).where(Block.user_id == user_id, Block.blocked_id == blocked_id)
        )

    def blocked_by(self, user_id: UUID) -> Sequence[User]:
        return [
            block.blocked
            for block in self._session.scalars(select(Block).where(Block.user_id == user_id))
        ]

    def hidden_from(self, user_id: UUID) -> set[UUID]:
        """Everyone this person blocked, and everyone who blocked them."""
        rows = self._session.execute(
            select(Block.user_id, Block.blocked_id).where(
                or_(Block.user_id == user_id, Block.blocked_id == user_id)
            )
        )
        return {other for row in rows for other in row if other != user_id}

    def report(self, report: Report) -> None:
        self._session.add(report)
