from uuid import UUID

from app.core.config import Settings
from app.core.errors import ForbiddenError, NotFoundError
from app.domain.catalog import RANKS
from app.models import Membership, Project, ProjectRole, Requirement, User
from app.models.project import CLOSED, OPEN
from app.repositories.projects import Search
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import Feed, ProjectCard, ProjectCreate, ProjectDetail
from app.schemas.review import ShowcaseCard
from app.services.clock import Clock
from app.services.ending import end_project
from app.services.presenter import Presenter, person, requirement_responses
from app.services.readiness import Readiness

STRONG_SHOWN, INTERESTS_SHOWN, ONE_CHANGE_SHOWN = 6, 6, 6
RESULTS_SHOWN = 60


class ProjectService:
    """Starting, finding and ending projects."""

    def __init__(self, uow: UnitOfWork, settings: Settings, clock: Clock) -> None:
        self._uow = uow
        self._settings = settings
        self._clock = clock

    def create(self, owner: User, wanted: ProjectCreate) -> ProjectDetail:
        Readiness(self._uow, self._settings).require_can_start(owner)
        now = self._clock.now()

        mentor = ProjectRole(position=0, name="Mentor", skills=[])
        project = Project(
            owner=owner,
            title=wanted.title,
            summary=wanted.summary,
            topic=wanted.topic,
            level=wanted.level,
            weeks=wanted.weeks,
            hours_per_week=wanted.hours_per_week,
            days=sorted(wanted.days),
            languages=wanted.languages,
            status=OPEN,
            created_at=now,
            roles=[
                mentor,
                *(
                    ProjectRole(position=i, name=r.name, skills=list(dict.fromkeys(r.skills)))
                    for i, r in enumerate(wanted.roles, start=1)
                ),
            ],
            requirements=[
                Requirement(position=i, text=text) for i, text in enumerate(wanted.requirements)
            ],
        )
        self._uow.projects.add(project)
        project.memberships.append(Membership(user=owner, role=mentor, joined_at=now))
        self._uow.commit()
        return self.detail(project.id, owner)

    def detail(self, project_id: UUID, viewer: User | None) -> ProjectDetail:
        project = self._visible(project_id, viewer)
        presenter = Presenter(self._uow, viewer)
        waiting = self._uow.requests.pending_of(viewer.id) if viewer else {}
        return ProjectDetail(
            **presenter.card(project).model_dump(),
            requirements=requirement_responses(project),
            rank=project.rank,
            repo_url=project.repo_url,
            live_url=project.live_url,
            roles=list(presenter.roles(project)),
            owner_record=presenter.record(project.owner),
            my_place=self._place(project, viewer, project.id in waiting),
            my_request_id=waiting.get(project.id),
        )

    @staticmethod
    def _place(project: Project, viewer: User | None, is_waiting: bool) -> str:
        if viewer is None:
            return "visitor"
        if project.owner_id == viewer.id:
            return "owner"
        if project.membership_of(viewer.id):
            return "member"
        return "pending" if is_waiting else "none"

    def _visible(self, project_id: UUID, viewer: User | None) -> Project:
        project = self._uow.projects.get(project_id)
        hidden = self._uow.safety.hidden_from(viewer.id) if viewer else set()
        if project is None or project.status == CLOSED or project.owner_id in hidden:
            raise NotFoundError("That project is closed or doesn’t exist.")
        return project

    def feed(self, user: User) -> Feed:
        """Projects chosen for one person. Each appears once, in the best place for it."""
        if user.onboarded_at is None:
            raise ForbiddenError("Finish your profile to see your matches.")
        presenter = Presenter(self._uow, user)
        marks = self._uow.projects.marks(user.id)
        waiting = self._uow.requests.pending_of(user.id)
        blocked = self._uow.safety.hidden_from(user.id)

        scored = []
        for project in self._uow.projects.open():
            fit = presenter.fit(project)
            if (
                fit is None
                or not project.open_roles
                or project.id in waiting
                or project.owner_id in blocked
                or marks.get(project.id) == "hidden"
            ):
                continue
            scored.append((project, fit))
        # Python's sort keeps the newest first among equal scores.
        scored.sort(key=lambda pair: pair[1].score, reverse=True)

        strong = [pair for pair in scored if pair[1].is_strong][: STRONG_SHOWN + 1]
        used = {project.id for project, _ in strong}
        interests = [
            pair for pair in scored if pair[0].id not in used and pair[0].topic in user.interests
        ][:INTERESTS_SHOWN]
        used |= {project.id for project, _ in interests}
        one_change = [pair for pair in scored if pair[0].id not in used and len(pair[1].gaps) == 1][
            :ONE_CHANGE_SHOWN
        ]

        def cards(pairs: list) -> list[ProjectCard]:  # type: ignore[type-arg]
            return [presenter.card(project, fit) for project, fit in pairs]

        return Feed(
            top=cards(strong[:1])[0] if strong else None,
            strong=cards(strong[1:]),
            interests=cards(interests),
            one_change=cards(one_change),
            hidden=sum(kind == "hidden" for kind in marks.values()),
        )

    def search(self, search: Search, viewer: User | None) -> list[ProjectCard]:
        """Every open project that matches. Signed-in people see their best fits first."""
        presenter = Presenter(self._uow, viewer)
        blocked = self._uow.safety.hidden_from(viewer.id) if viewer else set()
        cards = [
            presenter.card(project)
            for project in self._uow.projects.open(search)
            if project.owner_id not in blocked
            and project.open_roles
            and (not search.role or any(r.name == search.role for r in project.open_roles))
        ]
        cards.sort(key=lambda card: card.fit.score if card.fit else 0, reverse=True)
        return cards[:RESULTS_SHOWN]

    def saved(self, user: User) -> list[ProjectCard]:
        presenter = Presenter(self._uow, user)
        marks = self._uow.projects.marks(user.id)
        return [
            presenter.card(project)
            for project_id, kind in marks.items()
            if kind == "saved"
            and (project := self._uow.projects.get(project_id))
            and project.status == OPEN
        ]

    def mark(self, user: User, project_id: UUID, kind: str) -> None:
        self._visible(project_id, user)
        self._uow.projects.mark(user.id, project_id, kind)
        self._uow.commit()

    def unmark(self, user: User, project_id: UUID) -> None:
        self._uow.projects.unmark(user.id, project_id=project_id)
        self._uow.commit()

    def show_hidden(self, user: User) -> None:
        self._uow.projects.unmark(user.id, kind="hidden")
        self._uow.commit()

    def showcase(self, viewer: User | None, topic: str, rank: str) -> list[ShowcaseCard]:
        """Finished and reviewed projects, the best ones first."""
        blocked = self._uow.safety.hidden_from(viewer.id) if viewer else set()
        projects = [
            project
            for project in self._uow.projects.finished(topic, rank)
            if project.owner_id not in blocked
        ]
        # They come newest first, and Python's sort keeps that order within a rank.
        projects.sort(key=lambda project: RANKS.index(project.rank), reverse=True)
        return [
            ShowcaseCard(
                id=project.id,
                title=project.title,
                summary=project.summary,
                topic=project.topic,
                rank=project.rank,
                repo_url=project.repo_url,
                live_url=project.live_url,
                finished_at=project.finished_at or project.created_at,
                team=[person(m.user) for m in project.builders],
                mentor=person(project.owner),
            )
            for project in projects
        ]

    def close(self, owner: User, project_id: UUID) -> None:
        """Stop without finishing. Nobody on the team gets a mark for it."""
        project = self._owned(owner, project_id)
        news = f"{project.title} was closed by {owner.name}."
        end_project(self._uow, project, CLOSED, news, self._clock.now())
        self._uow.commit()

    def _owned(self, owner: User, project_id: UUID) -> Project:
        project = self._uow.projects.get(project_id, for_update=True)
        if project is None or project.owner_id != owner.id or project.status != OPEN:
            raise NotFoundError("You don’t have an open project here.")
        return project
