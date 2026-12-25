from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.setup import LIVE, REPO
from app.models.base import Base
from app.models.user import User

OPEN, REVIEW, FINISHED, CLOSED = "open", "review", "finished", "closed"


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'review', 'finished', 'closed')", name="status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(90))
    summary: Mapped[str] = mapped_column(String(1200))
    topic: Mapped[str] = mapped_column(String(30))
    level: Mapped[str] = mapped_column(String(20))
    weeks: Mapped[int] = mapped_column(SmallInteger)
    hours_per_week: Mapped[int] = mapped_column(SmallInteger)
    days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))
    languages: Mapped[list[str]] = mapped_column(ARRAY(String(30)))
    status: Mapped[str] = mapped_column(String(10), default=OPEN, index=True)
    created_at: Mapped[datetime] = mapped_column(index=True)
    finished_at: Mapped[datetime | None]
    rank: Mapped[str] = mapped_column(String(12), default="")  # given by the reviewer
    activity_checked_at: Mapped[datetime | None]  # when we last read its commits
    quiet_told_at: Mapped[datetime | None]  # when the mentor last heard it went quiet

    owner: Mapped[User] = relationship(lazy="joined", innerjoin=True)
    roles: Mapped[list["ProjectRole"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="ProjectRole.position"
    )
    memberships: Mapped[list["Membership"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="Membership.joined_at"
    )

    requirements: Mapped[list["Requirement"]] = relationship(
        cascade="all, delete-orphan", order_by="Requirement.position"
    )
    steps: Mapped[list["SetupStep"]] = relationship(cascade="all, delete-orphan", lazy="selectin")

    def link(self, step: str) -> str:
        return next((s.url for s in self.steps if s.key == step), "")

    @property
    def repo_url(self) -> str:
        return self.link(REPO)

    @property
    def live_url(self) -> str:
        return self.link(LIVE)

    @property
    def builders(self) -> list["Membership"]:
        """The team without its mentor."""
        return [m for m in self.members if m.user_id != self.owner_id]

    @property
    def members(self) -> list["Membership"]:
        """Everyone on the team now. People who left stay in `memberships`."""
        return [m for m in self.memberships if m.left_at is None]

    @property
    def open_roles(self) -> list["ProjectRole"]:
        taken = {m.role_id for m in self.members}
        return [role for role in self.roles if role.id not in taken]

    def membership_of(self, user_id: UUID) -> "Membership | None":
        return next((m for m in self.members if m.user_id == user_id), None)


class ProjectRole(Base):
    __tablename__ = "project_roles"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(40))
    skills: Mapped[list[str]] = mapped_column(ARRAY(String(40)))


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        # One person per role and one role per person, even if two requests race.
        Index("uq_memberships_role", "role_id", unique=True, postgresql_where="left_at IS NULL"),
        Index(
            "uq_memberships_person",
            "project_id",
            "user_id",
            unique=True,
            postgresql_where="left_at IS NULL",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[UUID] = mapped_column(ForeignKey("project_roles.id", ondelete="CASCADE"))
    joined_at: Mapped[datetime]
    left_at: Mapped[datetime | None]
    # True when leaving should show on their record: after the trial, with the project still going.
    left_midway: Mapped[bool] = mapped_column(default=False)
    credit: Mapped[str] = mapped_column(String(400), default="")  # what they say they did

    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)
    role: Mapped[ProjectRole] = relationship(lazy="joined", innerjoin=True)
    check_ins: Mapped[list["CheckIn"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="CheckIn.week"
    )
    confirmations: Mapped[list["CreditConfirmation"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )


class CheckIn(Base):
    __tablename__ = "check_ins"

    membership_id: Mapped[UUID] = mapped_column(
        ForeignKey("memberships.id", ondelete="CASCADE"), primary_key=True
    )
    week: Mapped[int] = mapped_column(SmallInteger, primary_key=True)  # from the day they joined
    done: Mapped[str] = mapped_column(String(500))
    next_up: Mapped[str] = mapped_column(String(500))
    blocker: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime]


class CreditConfirmation(Base):
    __tablename__ = "credit_confirmations"

    membership_id: Mapped[UUID] = mapped_column(
        ForeignKey("memberships.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )

    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)


class JoinRequest(Base):
    __tablename__ = "join_requests"
    __table_args__ = (
        Index(
            "uq_join_requests_pending",
            "project_id",
            "user_id",
            unique=True,
            postgresql_where="status = 'pending'",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[UUID] = mapped_column(ForeignKey("project_roles.id", ondelete="CASCADE"))
    note: Mapped[str] = mapped_column(String(600))
    status: Mapped[str] = mapped_column(String(10), default="pending")
    created_at: Mapped[datetime]

    project: Mapped[Project] = relationship(lazy="joined", innerjoin=True)
    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)
    role: Mapped[ProjectRole] = relationship(lazy="joined", innerjoin=True)


class ProjectMark(Base):
    """A project somebody saved for later, or hid from their feed."""

    __tablename__ = "project_marks"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    kind: Mapped[str] = mapped_column(String(6))  # saved or hidden


class Requirement(Base):
    """Something that has to work before the project counts as finished. Written by the mentor."""

    __tablename__ = "requirements"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    text: Mapped[str] = mapped_column(String(300))
    is_met: Mapped[bool] = mapped_column(default=False)  # ticked by the reviewer


class SetupStep(Base):
    """A step from `domain/setup.py` that the team has done."""

    __tablename__ = "setup_steps"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(20), primary_key=True)
    url: Mapped[str] = mapped_column(String(300), default="", index=True)
    is_skipped: Mapped[bool] = mapped_column(default=False)
    done_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    done_at: Mapped[datetime]

    done_by: Mapped[User | None] = relationship(lazy="joined")


class Commit(Base):
    """A commit on a project's main branch, as GitHub reported it."""

    __tablename__ = "commits"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    sha: Mapped[str] = mapped_column(String(40), primary_key=True)
    author: Mapped[str] = mapped_column(String(60))
    message: Mapped[str] = mapped_column(String(200))
    committed_at: Mapped[datetime]


class Review(Base):
    """One round of review. A project sent back gets a new round when it comes in again."""

    __tablename__ = "reviews"
    __table_args__ = (
        Index("uq_reviews_open", "project_id", unique=True, postgresql_where="decided_at IS NULL"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    reviewer_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB)  # what our checks found
    submitted_at: Mapped[datetime]
    decided_at: Mapped[datetime | None]
    is_approved: Mapped[bool] = mapped_column(default=False)
    feedback: Mapped[str] = mapped_column(String(2000), default="")

    project: Mapped[Project] = relationship(lazy="joined", innerjoin=True)
    reviewer: Mapped[User | None] = relationship(lazy="joined")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    week: Mapped[int] = mapped_column(SmallInteger)  # of the project, from 1
    stage: Mapped[str] = mapped_column(String(5), default="todo")  # todo, doing or done
    assignee_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime]
    details: Mapped[str] = mapped_column(String(1000), default="")
    commit_sha: Mapped[str] = mapped_column(String(40), default="")  # set when it's done
    commit_author: Mapped[str] = mapped_column(String(60), default="")
    sent_back: Mapped[str] = mapped_column(String(400), default="")  # why the mentor reopened it


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_project_id_created_at", "project_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime]

    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)


class ProjectLink(Base):
    __tablename__ = "project_links"
    __table_args__ = (UniqueConstraint("project_id", "url"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    label: Mapped[str] = mapped_column(String(60))
    url: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime]
