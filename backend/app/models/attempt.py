from datetime import datetime

from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Attempt(Base):
    """One counted attempt at something we limit. See RateLimiter."""

    __tablename__ = "attempts"
    __table_args__ = (Index("ix_attempts_key_made_at", "key", "made_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(64))
    made_at: Mapped[datetime]
