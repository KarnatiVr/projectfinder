from uuid import UUID

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.domain import setup
from app.models import Project, SetupStep, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import StepInput
from app.services.checks import Checks
from app.services.clock import Clock
from app.services.teams import TeamService


class SetupService:
    """The team's setup checklist. We check for ourselves whatever can be checked."""

    def __init__(self, uow: UnitOfWork, teams: TeamService, checks: Checks, clock: Clock) -> None:
        self._uow = uow
        self._teams = teams
        self._checks = checks
        self._clock = clock

    def finish_step(self, user: User, project_id: UUID, key: str, wanted: StepInput) -> None:
        project, _ = self._teams.require_team(user, project_id)
        step = setup.BY_KEY.get(key)
        if step is None:
            raise NotFoundError("That isn’t a setup step.")
        if project.owner_id == user.id:
            raise ForbiddenError("The team does the setup. That’s where the experience comes from.")
        if wanted.skip and not step.can_skip:
            raise AppError("Every project needs this step.")
        url = "" if wanted.skip else self._checked(project, key, wanted.url)

        done = next((s for s in project.steps if s.key == key), None)
        if done is None:
            done = SetupStep(key=key)
            project.steps.append(done)
        done.url, done.is_skipped = url, wanted.skip
        done.done_by, done.done_at = user, self._clock.now()
        self._uow.flush(otherwise="A teammate just finished this step.")
        self._uow.commit()

    def _checked(self, project: Project, key: str, url: str) -> str:
        """The link to keep for this step. Raises when the work isn't really there."""
        if key == setup.REPO:
            return self._repo(project, url)
        if key == setup.PIPELINE:
            self._pipeline(project)
        if key == setup.SCAN:
            return self._scan(url)
        if key == setup.LIVE:
            return self._live(url)
        return ""

    def _repo(self, project: Project, url: str) -> str:
        name = setup.repo_name(url)
        if not name:
            raise AppError("Paste the repository’s address, such as github.com/you/project.")
        repo = self._checks.repo(name)
        if repo is None:
            raise AppError("We can’t open that repository. Make sure it exists and is public.")
        link = f"https://github.com/{repo.name}"
        tasks = self._uow.workspace.tasks(project.id)
        if project.repo_url not in ("", link) and any(task.commit_sha for task in tasks):
            raise ConflictError(
                "Tasks are already finished with commits from the first repository."
            )
        if self._uow.projects.repo_is_used(link, by_another_than=project.id):
            raise ConflictError("Another team is using that repository. Create a new one.")
        return link

    def _pipeline(self, project: Project) -> None:
        name = setup.repo_name(project.repo_url)
        repo = self._checks.repo(name) if name else None
        if repo is None:
            raise AppError("Create the GitHub repository first.")
        problem = {
            "none": "We can’t find a pipeline run on your main branch yet.",
            "running": "Your pipeline is still running. Check again when it’s done.",
            "failure": "Your last pipeline run failed. Fix it, then check again.",
        }.get(self._checks.pipeline(repo))
        if problem:
            raise AppError(problem)

    def _scan(self, url: str) -> str:
        key = setup.scan_key(url)
        if not key:
            raise AppError("Paste your project’s address from sonarcloud.io.")
        if self._checks.scan(key) is None:
            raise AppError("We can’t see a finished scan there. Check that the project is public.")
        return url

    def _live(self, url: str) -> str:
        address = setup.live_address(url)
        if not address:
            raise AppError("Paste your onrender.com, pages.dev or workers.dev address.")
        if not self._checks.opens(address):
            raise AppError("That address doesn’t open. Check your hosting page for errors.")
        return address
