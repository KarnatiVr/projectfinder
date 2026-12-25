from datetime import timedelta
from uuid import UUID

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.domain.checkins import current_week
from app.domain.setup import LIVE, SCAN, repo_name, scan_key
from app.models import CheckIn, Project, Review, User
from app.models.project import FINISHED, OPEN, REVIEW
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.review import (
    Contribution,
    Decision,
    Evidence,
    ReviewCard,
    ReviewDetail,
    ReviewQueue,
)
from app.services.checks import Checks, Scan
from app.services.clock import Clock
from app.services.ending import end_project
from app.services.presenter import person, requirement_responses, step_responses, task_response
from app.services.teams import TeamService

# A reviewer who hasn't answered by then can be replaced by any other mentor.
REVIEWER_HAS = timedelta(days=5)
TINY = 300  # lines of code. SonarQube is happy with an empty page, so we point it out ourselves.


class ReviewService:
    """A finished project is judged by a mentor who didn't lead it."""

    def __init__(self, uow: UnitOfWork, teams: TeamService, checks: Checks, clock: Clock) -> None:
        self._uow = uow
        self._teams = teams
        self._checks = checks
        self._clock = clock

    # Handing in

    def submit(self, user: User, project_id: UUID) -> None:
        project, _ = self._teams.require_team(user, project_id)
        if problem := self._teams.submit_problem(project):
            raise AppError(problem)
        scan = self._look(project)

        # The checks can take a minute, so make sure nothing changed in the meantime.
        locked = self._uow.projects.get(project_id, for_update=True)
        if locked is None or locked.status != OPEN:
            raise ConflictError("A teammate already handed it in.")
        now = self._clock.now()
        reviewer = self._pick_reviewer(locked)
        locked.status = REVIEW
        self._uow.reviews.add(
            Review(
                project=locked,
                reviewer=reviewer,
                submitted_at=now,
                evidence={**vars(scan), "is_tiny": scan.lines < TINY},
            )
        )
        self._uow.flush(otherwise="A teammate already handed it in.")
        if reviewer:
            self._tell(reviewer.id, f"Please review {locked.title}.", f"/reviews/{locked.id}")
        for member in locked.members:
            if member.user_id != user.id:
                news = f"{user.name} handed in {locked.title} for review."
                self._tell(member.user_id, news, f"/team/{locked.id}")
        self._uow.commit()

    def _look(self, project: Project) -> Scan:
        """Check again what was true during setup, because a lot can break in six weeks."""
        repo = self._checks.repo(repo_name(project.repo_url))
        if repo is None:
            raise AppError("We can’t open your repository any more. Is it still public?")
        if self._checks.pipeline(repo) != "success":
            raise AppError("The last pipeline run on your main branch didn’t pass.")
        scan = self._checks.scan(scan_key(project.link(SCAN)))
        if scan is None:
            raise AppError("We can’t open your SonarQube project any more. Is it still public?")
        if scan.gate == "ERROR":
            raise AppError("SonarQube says the quality gate failed. Fix what it lists first.")
        if not self._checks.opens(project.link(LIVE)):
            raise AppError("Your live site doesn’t open. Check your hosting page for errors.")
        return scan

    def _pick_reviewer(self, project: Project) -> User | None:
        """Whoever has the fewest reviews to do. The same person again after sending it back."""
        waiting = self._uow.reviews.waiting()
        able = [mentor for mentor in self._uow.users.mentors() if self._can_review(mentor, project)]
        before = self._uow.reviews.latest(project.id)
        if before and before.reviewer in able:
            return before.reviewer
        busy = {m.id: sum(r.reviewer_id == m.id for r in waiting) for m in able}
        return min(able, key=lambda mentor: (busy[mentor.id], str(mentor.id)), default=None)

    def _can_review(self, mentor: User, project: Project) -> bool:
        was_on_team = any(m.user_id == mentor.id for m in project.memberships)
        return mentor.is_mentor and not was_on_team

    # Reviewing

    def queue(self, mentor: User) -> ReviewQueue:
        self._require_mentor(mentor)
        waiting = self._uow.reviews.waiting()
        return ReviewQueue(
            mine=[self._card(r) for r in waiting if r.reviewer_id == mentor.id],
            free=[
                self._card(r)
                for r in waiting
                if r.reviewer_id != mentor.id
                and self._is_free(r)
                and self._can_review(mentor, r.project)
            ],
        )

    def _is_free(self, review: Review) -> bool:
        is_late = self._clock.now() - review.submitted_at >= REVIEWER_HAS
        return review.reviewer is None or not review.reviewer.is_mentor or is_late

    @staticmethod
    def _card(review: Review) -> ReviewCard:
        return ReviewCard(
            project_id=review.project_id,
            title=review.project.title,
            topic=review.project.topic,
            mentor=person(review.project.owner),
            reviewer=person(review.reviewer) if review.reviewer else None,
            submitted_at=review.submitted_at,
        )

    def take(self, mentor: User, project_id: UUID) -> None:
        self._require_mentor(mentor)
        project = self._uow.projects.get(project_id, for_update=True)
        review = self._uow.reviews.current(project_id)
        if project is None or review is None or not self._can_review(mentor, project):
            raise NotFoundError("That project isn’t waiting for you.")
        if review.reviewer_id != mentor.id:
            if not self._is_free(review):
                raise ConflictError("Another mentor is already reviewing it.")
            review.reviewer = mentor
        self._uow.commit()

    def detail(self, mentor: User, project_id: UUID) -> ReviewDetail:
        self._require_mentor(mentor)
        review = self._uow.reviews.current(project_id)
        if review is None or not self._can_review(mentor, review.project):
            raise NotFoundError("That project isn’t waiting for you.")
        project = review.project
        tasks = self._uow.workspace.tasks(project.id)
        commits = {k.lower(): n for k, n in self._uow.projects.commit_counts(project.id).items()}
        return ReviewDetail(
            project_id=project.id,
            title=project.title,
            summary=project.summary,
            topic=project.topic,
            level=project.level,
            weeks=project.weeks,
            mentor=person(project.owner),
            is_mine=review.reviewer_id == mentor.id,
            submitted_at=review.submitted_at,
            requirements=requirement_responses(project),
            setup=step_responses(project),
            tasks=[task_response(project, task) for task in tasks],
            team=[
                Contribution(
                    person=person(m.user),
                    role=m.role.name,
                    tasks=sum(task.assignee_id == m.user_id for task in tasks),
                    commits=commits.get(m.user.github_login.lower(), 0)
                    if m.user.github_login
                    else 0,
                )
                for m in project.builders
            ],
            evidence=Evidence.model_validate(review.evidence),
            earlier_feedback=self._uow.reviews.earlier_feedback(project.id),
        )

    def decide(self, mentor: User, project_id: UUID, decision: Decision) -> None:
        self._require_mentor(mentor)
        project = self._uow.projects.get(project_id, for_update=True)
        review = self._uow.reviews.current(project_id)
        if project is None or review is None or review.reviewer_id != mentor.id:
            raise NotFoundError("That project isn’t waiting for you.")
        for requirement in project.requirements:
            requirement.is_met = requirement.id in decision.met
        if decision.is_approved and not all(r.is_met for r in project.requirements):
            raise AppError("Every requirement has to work before you approve it.")
        now = self._clock.now()
        review.decided_at = now
        review.is_approved = decision.is_approved
        review.feedback = decision.feedback
        if decision.is_approved:
            project.rank = decision.rank or ""
            news = f"{project.title} is approved as {project.rank}. Now write what you did."
            end_project(self._uow, project, FINISHED, news, now)
            self._tell(project.owner_id, news.split(". ")[0] + ".", f"/projects/{project.id}")
        else:
            self._send_back(project, review)
        self._uow.commit()

    def _send_back(self, project: Project, review: Review) -> None:
        project.status = OPEN
        now = self._clock.now()
        for member in project.members:
            # Nobody could send updates while it was away, so nobody missed any.
            done = {check_in.week for check_in in member.check_ins}
            first = current_week(member.joined_at, review.submitted_at)
            for week in range(first, current_week(member.joined_at, now)):
                if week not in done:
                    text = "In review"
                    member.check_ins.append(
                        CheckIn(week=week, done=text, next_up=text, created_at=now)
                    )
            news = f"{project.title} needs more work before it can be approved. Read the feedback."
            self._tell(member.user_id, news, f"/team/{project.id}")

    def _tell(self, user_id: UUID, text: str, path: str) -> None:
        self._uow.notifications.add(user_id=user_id, text=text, path=path, now=self._clock.now())

    @staticmethod
    def _require_mentor(user: User) -> None:
        if not user.is_mentor:
            raise ForbiddenError("Only mentors review projects.")
