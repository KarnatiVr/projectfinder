"""What somebody still has to do before they can join or start a project."""

from app.core.errors import ForbiddenError
from app.models import User
from app.repositories.unit_of_work import UnitOfWork

MAX_ACTIVE_PROJECTS = 3  # taking on too much is how people end up ghosting a team


class Readiness:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def join_problem(self, user: User) -> str:
        """Why this person can't join a team yet, or an empty string."""
        if not user.onboarded_at:
            return "Finish your profile first, so teams know who is asking."
        if not user.github_id and not any(skill.proof_url for skill in user.skills):
            return "Connect GitHub, or add a link that proves one of your skills."
        if self._uow.projects.active_count(user.id) >= MAX_ACTIVE_PROJECTS:
            return f"You’re on {MAX_ACTIVE_PROJECTS} active projects. Finish one before you join."
        return ""

    def require_can_join(self, user: User) -> None:
        if problem := self.join_problem(user):
            raise ForbiddenError(problem)

    def require_can_start(self, user: User) -> None:
        self.require_can_join(user)
        if not user.accountable_at:
            raise ForbiddenError("Pass the short accountability check before you start a project.")
