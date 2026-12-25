from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.models import (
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
from app.models.project import FINISHED, OPEN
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
        """Open and finished projects this person is on now."""
        query = (
            select(Project)
            .join(Membership, Membership.project_id == Project.id)
            .where(
                Membership.user_id == user_id,
                Membership.left_at.is_(None),
                Project.status.in_((OPEN, FINISHED)),
            )
            .order_by(Project.status.desc(), Project.created_at.desc())
        )
        return self._session.scalars(query).all()

    def active_count(self, user_id: UUID) -> int:
        query = (
            select(func.count())
            .select_from(Membership)
            .join(Project, Membership.project_id == Project.id)
            .where(
                Membership.user_id == user_id,
                Membership.left_at.is_(None),
                Project.status == OPEN,
            )
        )
        return self._session.scalar(query) or 0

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
