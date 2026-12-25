from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.models import (
    Commit,
    CreditConfirmation,
    JoinRequest,
    Membership,
    Message,
    Project,
    ProjectLink,
    ProjectMark,
    ProjectRole,
    Review,
    SetupStep,
    Task,
)
from app.models.project import FINISHED, OPEN, REVIEW
from app.repositories.base import Repository

# The feed scores projects in Python, so it looks at the newest ones only. When Karma Sphere has
# more open projects than this, narrow them down by skill in SQL first.
NEWEST = 500


@dataclass(frozen=True)
class Search:
    text: str = ""
    role: str = ""
    topic: str = ""
    level: str = ""
    language: str = ""
    max_hours: int = 0


class ProjectRepository(Repository):
    def get(self, project_id: UUID, *, for_update: bool = False) -> Project | None:
        """`for_update` makes other changes to this project wait, so two people can't
        be given the same role."""
        if not for_update:
            return self._session.get(Project, project_id)
        query = select(Project).where(Project.id == project_id).with_for_update(of=Project)
        return self._session.scalar(query.execution_options(populate_existing=True))

    def add(self, project: Project) -> None:
        self._session.add(project)
        self._session.flush()

    def open(self, search: Search | None = None) -> Sequence[Project]:
        query = select(Project).where(Project.status == OPEN)
        if search:
            query = query.where(*self._filters(search))
        return self._session.scalars(query.order_by(Project.created_at.desc()).limit(NEWEST)).all()

    @staticmethod
    def _filters(search: Search) -> list:  # type: ignore[type-arg]
        filters: list = []  # type: ignore[type-arg]
        for word in search.text.split()[:6]:
            like = f"%{word.replace('%', '').replace('_', '')}%"
            skills = func.array_to_string(ProjectRole.skills, " ")
            filters.append(
                or_(
                    Project.title.ilike(like),
                    Project.summary.ilike(like),
                    Project.topic.ilike(like),
                    Project.roles.any(or_(ProjectRole.name.ilike(like), skills.ilike(like))),
                )
            )
        if search.topic:
            filters.append(Project.topic == search.topic)
        if search.level:
            filters.append(Project.level == search.level)
        if search.language:
            filters.append(Project.languages.contains([search.language]))
        if search.max_hours:
            filters.append(Project.hours_per_week <= search.max_hours)
        return filters

    def of_member(self, user_id: UUID) -> Sequence[Project]:
        """Projects this person is on now."""
        query = (
            select(Project)
            .join(Membership, Membership.project_id == Project.id)
            .where(
                Membership.user_id == user_id,
                Membership.left_at.is_(None),
                Project.status.in_((OPEN, REVIEW, FINISHED)),
            )
            .order_by(Project.status.desc(), Project.created_at.desc())
        )
        return self._session.scalars(query).all()

    def active_count(self, user_id: UUID) -> int:
        """Teams this person is building in. Projects they mentor don't count."""
        query = (
            select(func.count())
            .select_from(Membership)
            .join(Project, Membership.project_id == Project.id)
            .where(
                Membership.user_id == user_id,
                Membership.left_at.is_(None),
                Project.owner_id != user_id,
                Project.status.in_((OPEN, REVIEW)),
            )
        )
        return self._session.scalar(query) or 0

    def owned_count(self, user_id: UUID, *statuses: str) -> int:
        query = select(func.count()).where(
            Project.owner_id == user_id, Project.status.in_(statuses)
        )
        return self._session.scalar(query) or 0

    def finished(self, topic: str = "", rank: str = "") -> Sequence[Project]:
        query = select(Project).where(Project.status == FINISHED, Project.rank != "")
        if topic:
            query = query.where(Project.topic == topic)
        if rank:
            query = query.where(Project.rank == rank)
        return self._session.scalars(query.order_by(Project.finished_at.desc()).limit(200)).all()

    def with_repo(self) -> Sequence[Project]:
        """Projects being built that have a repository to look at."""
        query = select(Project).where(
            Project.status == OPEN, Project.steps.any(SetupStep.key == "repo")
        )
        return self._session.scalars(query).all()

    def repo_is_used(self, url: str, by_another_than: UUID) -> bool:
        query = select(SetupStep.project_id).where(
            SetupStep.key == "repo",
            func.lower(SetupStep.url) == url.lower(),
            SetupStep.project_id != by_another_than,
        )
        return self._session.scalar(query.limit(1)) is not None

    # Commits

    def add_commits(self, commits: Sequence[Commit]) -> None:
        for commit in commits:
            self._session.merge(commit)

    def commits(self, project_id: UUID, since: datetime) -> Sequence[Commit]:
        query = select(Commit).where(Commit.project_id == project_id, Commit.committed_at >= since)
        return self._session.scalars(query.order_by(Commit.committed_at.desc())).all()

    def last_commit_at(self, project_id: UUID) -> datetime | None:
        return self._session.scalar(
            select(func.max(Commit.committed_at)).where(Commit.project_id == project_id)
        )

    def commit_counts(self, project_id: UUID) -> dict[str, int]:
        query = select(Commit.author, func.count()).where(Commit.project_id == project_id)
        return dict(self._session.execute(query.group_by(Commit.author)).tuples().all())

    def confirmed_work(self, user_id: UUID) -> Sequence[Membership]:
        """Finished projects where a teammate confirmed what this person did."""
        query = (
            select(Membership)
            .join(Project, Membership.project_id == Project.id)
            .where(
                Membership.user_id == user_id,
                Membership.left_at.is_(None),
                Project.status == FINISHED,
                Membership.confirmations.any(),
            )
            .order_by(Project.finished_at.desc())
        )
        return self._session.scalars(query).all()

    def records(self, user_ids: Sequence[UUID]) -> dict[UUID, tuple[int, int]]:
        """For each person: projects finished with confirmed work, and projects left midway."""
        records = {user_id: (0, 0) for user_id in user_ids}
        finished = (
            select(Membership.user_id, func.count())
            .join(Project, Membership.project_id == Project.id)
            .where(
                Membership.user_id.in_(user_ids),
                Membership.left_at.is_(None),
                Project.status == FINISHED,
                Membership.confirmations.any(),
            )
            .group_by(Membership.user_id)
        )
        for user_id, count in self._session.execute(finished):
            records[user_id] = (count, 0)
        left = (
            select(Membership.user_id, func.count())
            .where(Membership.user_id.in_(user_ids), Membership.left_midway)
            .group_by(Membership.user_id)
        )
        for user_id, count in self._session.execute(left):
            records[user_id] = (records[user_id][0], count)
        return records

    def confirm_credit(self, membership_id: UUID, user_id: UUID) -> None:
        self._session.execute(
            insert(CreditConfirmation)
            .values(membership_id=membership_id, user_id=user_id)
            .on_conflict_do_nothing()
        )

    # Saved and hidden

    def marks(self, user_id: UUID) -> dict[UUID, str]:
        query = select(ProjectMark).where(ProjectMark.user_id == user_id)
        return {mark.project_id: mark.kind for mark in self._session.scalars(query)}

    def mark(self, user_id: UUID, project_id: UUID, kind: str) -> None:
        statement = insert(ProjectMark).values(user_id=user_id, project_id=project_id, kind=kind)
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=["user_id", "project_id"], set_={"kind": kind}
            )
        )

    def unmark(self, user_id: UUID, *, project_id: UUID | None = None, kind: str = "") -> None:
        statement = delete(ProjectMark).where(ProjectMark.user_id == user_id)
        if project_id:
            statement = statement.where(ProjectMark.project_id == project_id)
        if kind:
            statement = statement.where(ProjectMark.kind == kind)
        self._session.execute(statement)


class RequestRepository(Repository):
    def get(self, request_id: UUID) -> JoinRequest | None:
        return self._session.get(JoinRequest, request_id)

    def add(self, request: JoinRequest) -> None:
        self._session.add(request)

    def refresh(self, request: JoinRequest) -> None:
        self._session.refresh(request)

    def received(self, owner_id: UUID) -> Sequence[JoinRequest]:
        query = (
            select(JoinRequest)
            .join(Project, JoinRequest.project_id == Project.id)
            .where(
                Project.owner_id == owner_id,
                Project.status == OPEN,
                JoinRequest.status == "pending",
            )
        )
        return self._session.scalars(query.order_by(JoinRequest.created_at)).all()

    def sent(self, user_id: UUID) -> Sequence[JoinRequest]:
        query = select(JoinRequest).where(
            JoinRequest.user_id == user_id, JoinRequest.status != "withdrawn"
        )
        return self._session.scalars(query.order_by(JoinRequest.created_at.desc()).limit(30)).all()

    def pending_of(self, user_id: UUID) -> dict[UUID, UUID]:
        """Project id -> request id, for requests still waiting for an answer."""
        query = select(JoinRequest.project_id, JoinRequest.id).where(
            JoinRequest.user_id == user_id, JoinRequest.status == "pending"
        )
        return {project_id: request_id for project_id, request_id in self._session.execute(query)}

    def pending_for_role(self, role_id: UUID) -> Sequence[JoinRequest]:
        query = select(JoinRequest).where(
            JoinRequest.role_id == role_id, JoinRequest.status == "pending"
        )
        return self._session.scalars(query).all()

    def pending_for_project(self, project_id: UUID) -> Sequence[JoinRequest]:
        query = select(JoinRequest).where(
            JoinRequest.project_id == project_id, JoinRequest.status == "pending"
        )
        return self._session.scalars(query).all()


class WorkspaceRepository(Repository):
    """What a team keeps together: tasks, messages and links."""

    def drop_tasks_of(self, project_id: UUID, user_id: UUID) -> None:
        """Unfinished tasks go back to the list when somebody leaves."""
        for task in self.tasks(project_id):
            if task.assignee_id == user_id and task.stage != "done":
                task.assignee_id, task.stage = None, "todo"

    def tasks(self, project_id: UUID) -> Sequence[Task]:
        query = select(Task).where(Task.project_id == project_id)
        return self._session.scalars(query.order_by(Task.week, Task.created_at)).all()

    def task(self, project_id: UUID, task_id: UUID) -> Task | None:
        return self._session.scalar(
            select(Task).where(Task.id == task_id, Task.project_id == project_id)
        )

    def messages(self, project_id: UUID, limit: int = 100) -> Sequence[Message]:
        query = select(Message).where(Message.project_id == project_id)
        newest = self._session.scalars(query.order_by(Message.created_at.desc()).limit(limit))
        return list(newest)[::-1]

    def links(self, project_id: UUID) -> Sequence[ProjectLink]:
        query = select(ProjectLink).where(ProjectLink.project_id == project_id)
        return self._session.scalars(query.order_by(ProjectLink.created_at)).all()

    def link(self, project_id: UUID, link_id: UUID) -> ProjectLink | None:
        return self._session.scalar(
            select(ProjectLink).where(
                ProjectLink.id == link_id, ProjectLink.project_id == project_id
            )
        )

    def add(self, item: Task | Message | ProjectLink) -> None:
        self._session.add(item)

    def delete(self, item: Task | ProjectLink) -> None:
        self._session.delete(item)


class ReviewRepository(Repository):
    def add(self, review: Review) -> None:
        self._session.add(review)

    def current(self, project_id: UUID) -> Review | None:
        """The round that is waiting for a decision."""
        return self._session.scalar(
            select(Review).where(Review.project_id == project_id, Review.decided_at.is_(None))
        )

    def latest(self, project_id: UUID) -> Review | None:
        query = select(Review).where(Review.project_id == project_id)
        return self._session.scalar(query.order_by(Review.submitted_at.desc()).limit(1))

    def earlier_feedback(self, project_id: UUID) -> str:
        """Why it was sent back last time, or an empty string."""
        query = (
            select(Review.feedback)
            .where(Review.project_id == project_id, Review.decided_at.is_not(None))
            .order_by(Review.decided_at.desc())
        )
        return self._session.scalar(query.limit(1)) or ""

    def waiting(self) -> Sequence[Review]:
        query = select(Review).where(Review.decided_at.is_(None))
        return self._session.scalars(query.order_by(Review.submitted_at)).all()
