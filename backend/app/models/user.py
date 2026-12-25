from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, ForeignKey, SmallInteger, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(254), unique=True)  # always lower case
    password_hash: Mapped[str | None] = mapped_column(String(255))  # None: signs in with GitHub
    name: Mapped[str] = mapped_column(String(80))
    mobile: Mapped[str] = mapped_column(String(10), default="")  # private, not confirmed yet

    status: Mapped[str] = mapped_column(String(40), default="")
    city: Mapped[str] = mapped_column(String(80), default="")
    about: Mapped[str] = mapped_column(String(600), default="")
    starting_level: Mapped[str] = mapped_column(String(20), default="Beginner")
    hours_per_week: Mapped[int] = mapped_column(SmallInteger, default=0)
    days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), default=list)  # 0 is Monday
    languages: Mapped[list[str]] = mapped_column(ARRAY(String(30)), default=list)
    interests: Mapped[list[str]] = mapped_column(ARRAY(String(30)), default=list)

    github_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    github_login: Mapped[str] = mapped_column(String(60), default="")
    onboarded_at: Mapped[datetime | None]
    is_mentor: Mapped[bool] = mapped_column(default=False)  # given by an admin
    accountable_at: Mapped[datetime | None]  # passed the check for starting projects
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    skills: Mapped[list["UserSkill"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="UserSkill.name"
    )


class UserSkill(Base):
    __tablename__ = "user_skills"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    proof_url: Mapped[str] = mapped_column(String(300), default="")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(300))
    path: Mapped[str] = mapped_column(String(120))  # where in the app it leads
    created_at: Mapped[datetime]
    read_at: Mapped[datetime | None]


class Block(Base):
    """`user_id` doesn't want to see `blocked_id`. It hides them from each other."""

    __tablename__ = "blocks"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    blocked_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )

    blocked: Mapped[User] = relationship(foreign_keys=[blocked_id], lazy="joined")


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reporter_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    reported_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(String(60))
    details: Mapped[str] = mapped_column(String(1000), default="")
    created_at: Mapped[datetime]
