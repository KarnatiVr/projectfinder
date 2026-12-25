import logging
from datetime import timedelta
from uuid import UUID

from app.core.errors import AppError
from app.domain.setup import repo_name
from app.models import Commit, Project, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import Activity, DayActivity
from app.services.checks import Checks
from app.services.clock import Clock

logger = logging.getLogger(__name__)
DAYS_SHOWN = 14
QUIET_AFTER = timedelta(days=3)
WAIT_BETWEEN = timedelta(minutes=5)


class ActivityService:
    """Reads commits so a stuck team is noticed early. It never scores anybody."""

    def __init__(self, uow: UnitOfWork, checks: Checks, clock: Clock) -> None:
        self._uow = uow
        self._checks = checks
        self._clock = clock

    def refresh(self, project: Project) -> None:
        now = self._clock.now()
        last = project.activity_checked_at
        name = repo_name(project.repo_url)
        if not name or (last and now - last < WAIT_BETWEEN):
            return
        # Look back a little further than last time: a merge can bring in older commits.
        since = last - timedelta(days=2) if last else now - timedelta(days=60)
        found = self._checks.commits(name, since)
        self._uow.projects.add_commits(
            [
                Commit(
                    project_id=project.id,
                    sha=commit.sha,
                    author=commit.author,
                    message=commit.message,
                    committed_at=commit.at,
                )
                for commit in found
            ]
        )
        project.activity_checked_at = now
        self._uow.commit()

    def check_all(self) -> dict[str, int]:
        """The daily job: read every team's commits and tell mentors about quiet teams."""
        told = failed = 0
        projects = self._uow.projects.with_repo()
        for project_id in [project.id for project in projects]:
            project = self._uow.projects.get(project_id)
            if project is None:
                continue
            try:
                self.refresh(project)
            except AppError as error:
                logger.warning("Could not read %s: %s", project_id, error.message)
                failed += 1
                continue
            told += self._tell_if_quiet(project)
        return {"teams": len(projects), "quiet": told, "failed": failed}

    def _tell_if_quiet(self, project: Project) -> bool:
        if not self.is_quiet(project):
            return False
        last = self._uow.projects.last_commit_at(project.id)
        if project.quiet_told_at and (last is None or last < project.quiet_told_at):
            return False  # they know about this quiet spell
        now = self._clock.now()
        project.quiet_told_at = now
        self._uow.notifications.add(
            user_id=project.owner_id,
            text=f"No new code on {project.title} for 3 days. Ask the team if they’re stuck.",
            path=f"/team/{project.id}",
            now=now,
        )
        self._uow.commit()
        return True

    def is_quiet(self, project: Project) -> bool:
        if not project.repo_url or not project.builders:
            return False
        started = [step.done_at for step in project.steps if step.key == "repo"]
        joined = [member.joined_at for member in project.builders]
        last = self._uow.projects.last_commit_at(project.id)
        return self._clock.now() - max(*started, *joined, last or started[0]) >= QUIET_AFTER

    def summary(self, project: Project) -> Activity:
        today = self._clock.now().date()
        days = [today - timedelta(days=ago) for ago in range(DAYS_SHOWN - 1, -1, -1)]
        since = self._clock.now() - timedelta(days=DAYS_SHOWN)
        commits = self._uow.projects.commits(project.id, since)
        per_day = dict.fromkeys(days, 0)
        for commit in commits:
            if commit.committed_at.date() in per_day:
                per_day[commit.committed_at.date()] += 1
        by_person: dict[UUID, int] = {}
        for member in project.builders:
            by_person[member.user_id] = self.count_for(member.user, [c.author for c in commits])
        return Activity(
            days=[DayActivity(day=day, commits=count) for day, count in per_day.items()],
            by_person=by_person,
            last_commit_at=self._uow.projects.last_commit_at(project.id),
            checked_at=project.activity_checked_at,
            is_quiet=self.is_quiet(project),
        )

    @staticmethod
    def count_for(user: User, authors: list[str]) -> int:
        login = user.github_login.lower()
        return sum(author.lower() == login for author in authors) if login else 0
