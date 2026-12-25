"""Every model is imported here so migrations can see it."""

from app.models.attempt import Attempt
from app.models.base import Base
from app.models.project import (
    CheckIn,
    CreditConfirmation,
    JoinRequest,
    Membership,
    Message,
    Project,
    ProjectLink,
    ProjectMark,
    ProjectRole,
    Task,
)
from app.models.token import LoginSession, PasswordReset
from app.models.user import Block, Notification, Report, User, UserSkill

__all__ = [
    "Attempt",
    "Base",
    "Block",
    "CheckIn",
    "CreditConfirmation",
    "JoinRequest",
    "LoginSession",
    "Membership",
    "Message",
    "Notification",
    "PasswordReset",
    "Project",
    "ProjectLink",
    "ProjectMark",
    "ProjectRole",
    "Report",
    "Task",
    "User",
    "UserSkill",
]
