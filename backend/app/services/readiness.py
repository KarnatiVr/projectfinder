"""What somebody still has to do before they can join a team or start a project."""

from app.core.config import Settings
from app.core.errors import ForbiddenError
from app.models import User
from app.models.project import OPEN, REVIEW
from app.repositories.unit_of_work import UnitOfWork

MAX_ACTIVE_PROJECTS = 3  # taking on too much is how people end up ghosting a team
MAX_MENTORED = 2  # a mentor who can't keep up is worse than no mentor


class Readiness:
    def __init__(self, uow: UnitOfWork, settings: Settings) -> None:
        self._uow = uow
        self._settings = settings

    def join_problem(self, user: User) -> str:
        """Why this person can't join a team yet, or an empty string."""
        if not user.onboarded_at:
            return "Finish your profile first, so teams know who is asking."
        if self._settings.has_github:
            if not user.github_id:
                return "Connect GitHub. Every project is built there, and it shows your work."
        elif not any(skill.proof_url for skill in user.skills):
            return "Add a link that proves one of your skills."
        if self._uow.projects.active_count(user.id) >= MAX_ACTIVE_PROJECTS:
            return f"You’re on {MAX_ACTIVE_PROJECTS} active projects. Finish one before you join."
        return ""

    def start_problem(self, user: User) -> str:
        """Why this person can't start a project, or an empty string."""
        if not user.is_mentor:
            return "Only mentors start projects."
        if not user.onboarded_at:
            return "Finish your profile first, so people know who they’re learning from."
        if self._uow.projects.owned_count(user.id, OPEN, REVIEW) >= MAX_MENTORED:
            return f"You’re mentoring {MAX_MENTORED} teams. Finish one before you start another."
        return ""

    def require_can_join(self, user: User) -> None:
        if problem := self.join_problem(user):
            raise ForbiddenError(problem)

    def require_can_start(self, user: User) -> None:
        if problem := self.start_problem(user):
            raise ForbiddenError(problem)
        if not user.accountable_at:
            raise ForbiddenError("Pass the short accountability check before you start a project.")
