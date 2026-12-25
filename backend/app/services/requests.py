from dataclasses import replace
from uuid import UUID

from app.core.config import Settings
from app.core.errors import AppError, ConflictError, NotFoundError
from app.domain.levels import current_level
from app.domain.matching import Matcher
from app.models import JoinRequest, Membership, Project, User
from app.models.project import OPEN
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import (
    Applicant,
    FitResponse,
    JoinRequestCreate,
    ReceivedRequest,
    Requests,
    SentRequest,
)
from app.schemas.user import SkillResponse
from app.services.clock import Clock
from app.services.presenter import Presenter, fit_response, opening
from app.services.readiness import MAX_ACTIVE_PROJECTS, Readiness

MAX_WAITING = 10


class RequestService:
    """Asking to join a project, and answering."""

    def __init__(self, uow: UnitOfWork, settings: Settings, clock: Clock) -> None:
        self._uow = uow
        self._settings = settings
        self._clock = clock

    def ask(self, user: User, project_id: UUID, wanted: JoinRequestCreate) -> None:
        Readiness(self._uow, self._settings).require_can_join(user)
        project = self._uow.projects.get(project_id)
        hidden = self._uow.safety.hidden_from(user.id)
        if project is None or project.status != OPEN or project.owner_id in hidden:
            raise NotFoundError("That project isn’t taking people any more.")
        if project.membership_of(user.id):
            raise ConflictError("You’re already on this team.")
        role = next((r for r in project.open_roles if r.id == wanted.role_id), None)
        if role is None:
            raise ConflictError("Somebody just took that role. Pick another one.")
        if len(self._uow.requests.pending_of(user.id)) >= MAX_WAITING:
            raise AppError(f"You have {MAX_WAITING} requests waiting. Withdraw one first.")

        now = self._clock.now()
        self._uow.requests.add(
            JoinRequest(
                project=project,
                user=user,
                role=role,
                note=wanted.note,
                status="pending",
                created_at=now,
            )
        )
        self._uow.flush(otherwise="You already asked to join this project.")
        self._uow.notifications.add(
            user_id=project.owner_id,
            text=f"{user.name} asked to join {project.title}.",
            path="/requests",
            now=now,
        )
        self._uow.commit()

    def all_for(self, user: User) -> Requests:
        presenter = Presenter(self._uow, None)
        hidden = self._uow.safety.hidden_from(user.id)
        received = [r for r in self._uow.requests.received(user.id) if r.user_id not in hidden]
        records = presenter.records(r.user for r in received)
        return Requests(
            received=[
                ReceivedRequest(
                    id=r.id,
                    project_id=r.project_id,
                    project_title=r.project.title,
                    role=r.role.name,
                    note=r.note,
                    created_at=r.created_at,
                    applicant=Applicant(
                        id=r.user.id,
                        name=r.user.name,
                        status=r.user.status,
                        city=r.user.city,
                        level=current_level(r.user.starting_level, records[r.user_id].finished),
                        github_login=r.user.github_login,
                        skills=[SkillResponse.model_validate(s) for s in r.user.skills],
                        record=records[r.user_id],
                    ),
                    fit=self._fit_for_role(presenter, r),
                )
                for r in received
            ],
            sent=[
                SentRequest(
                    id=r.id,
                    project_id=r.project_id,
                    project_title=r.project.title,
                    role=r.role.name,
                    status=r.status,
                    created_at=r.created_at,
                )
                for r in self._uow.requests.sent(user.id)
            ],
        )

    @staticmethod
    def _fit_for_role(presenter: Presenter, request: JoinRequest) -> FitResponse:
        """Owners see the fit for the role that was asked for, not the person's best one.
        The reasons speak to the applicant, so the frontend shows the points and its own words."""
        wanted = opening(request.project)
        asked = replace(wanted, roles=[request.role.skills])
        return fit_response(Matcher(presenter.as_person(request.user)).fit(asked))

    def withdraw(self, user: User, request_id: UUID) -> None:
        request = self._uow.requests.get(request_id)
        if request is None or request.user_id != user.id or request.status != "pending":
            raise NotFoundError("That request was already answered.")
        request.status = "withdrawn"
        self._uow.commit()

    def decline(self, owner: User, request_id: UUID) -> None:
        request, project = self._to_answer(owner, request_id)
        self._decline(request, project, "went with someone else this time")
        self._uow.commit()

    def accept(self, owner: User, request_id: UUID) -> None:
        request, project = self._to_answer(owner, request_id)
        if all(role.id != request.role_id for role in project.open_roles):
            raise ConflictError("That role is already filled.")
        if self._uow.projects.active_count(request.user_id) >= MAX_ACTIVE_PROJECTS:
            raise ConflictError(f"{request.user.name} has joined other projects and is full now.")
        now = self._clock.now()
        request.status = "accepted"
        project.memberships.append(Membership(user=request.user, role=request.role, joined_at=now))
        self._uow.flush(otherwise="That role was just filled.")
        self._uow.notifications.add(
            user_id=request.user_id,
            text=f"You’re on the {project.title} team. Your one-week trial starts today.",
            path=f"/team/{project.id}",
            now=now,
        )
        for other in self._uow.requests.pending_for_role(request.role_id):
            self._decline(other, project, "filled the role you asked for")
        self._uow.commit()

    def _decline(self, request: JoinRequest, project: Project, why: str) -> None:
        request.status = "declined"
        self._uow.notifications.add(
            user_id=request.user_id,
            text=f"{project.title} {why}. Your Matches page has more projects for you.",
            path="/feed",
            now=self._clock.now(),
        )

    def _to_answer(self, owner: User, request_id: UUID) -> tuple[JoinRequest, Project]:
        request = self._uow.requests.get(request_id)
        if request is None or request.project.owner_id != owner.id:
            raise NotFoundError("We can’t find that request.")
        # Lock first, then look again: the answer may have changed while we waited.
        project = self._uow.projects.get(request.project_id, for_update=True)
        self._uow.requests.refresh(request)
        if project is None or project.status != OPEN or request.status != "pending":
            raise ConflictError("That request was already answered or withdrawn.")
        return request, project
