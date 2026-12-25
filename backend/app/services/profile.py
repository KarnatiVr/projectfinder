from collections.abc import Sequence
from uuid import UUID

from app.core.config import Settings
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.domain import accountability
from app.domain.levels import Experience, current_level, starting_level
from app.models import Notification, User, UserSkill
from app.models.project import FINISHED
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.user import (
    FinishedWork,
    MeResponse,
    ProfileUpdate,
    PublicProfile,
    SkillResponse,
)
from app.services.clock import Clock
from app.services.presenter import Presenter, person
from app.services.readiness import Readiness


class ProfileService:
    def __init__(self, uow: UnitOfWork, settings: Settings, clock: Clock) -> None:
        self._uow = uow
        self._settings = settings
        self._clock = clock

    def me(self, user: User) -> MeResponse:
        record = Presenter(self._uow, None).record(user)
        ready = Readiness(self._uow, self._settings)
        problem = ready.join_problem(user)
        return MeResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            mobile=user.mobile,
            status=user.status,
            city=user.city,
            about=user.about,
            level=current_level(user.starting_level, record.finished),
            hours_per_week=user.hours_per_week,
            days=user.days,
            languages=user.languages,
            interests=user.interests,
            skills=[SkillResponse.model_validate(skill) for skill in user.skills],
            github_login=user.github_login,
            is_onboarded=user.onboarded_at is not None,
            is_accountable=user.accountable_at is not None,
            is_mentor=user.is_mentor,
            is_admin=self._is_admin(user),
            start_problem=ready.start_problem(user),
            can_join=not problem,
            join_problem=problem,
            record=record,
            unread=self._uow.notifications.unread(user.id),
            requests_waiting=len(self._uow.requests.received(user.id)),
            reviews_waiting=sum(r.reviewer_id == user.id for r in self._uow.reviews.waiting()),
        )

    def update(self, user: User, changes: ProfileUpdate) -> MeResponse:
        if user.onboarded_at is None:
            if changes.experience is None:
                raise AppError("Answer the questions about your experience.")
            answers = Experience(**changes.experience.model_dump())
            user.starting_level = starting_level(answers)
            user.onboarded_at = self._clock.now()
        user.name = changes.name
        user.mobile = changes.mobile
        user.status = changes.status
        user.city = changes.city
        user.about = changes.about
        user.hours_per_week = changes.hours_per_week
        user.days = sorted(changes.days)
        user.languages = changes.languages
        user.interests = list(dict.fromkeys(changes.interests))
        self._set_skills(user, {skill.name: skill.proof_url for skill in changes.skills})
        self._uow.commit()
        return self.me(user)

    @staticmethod
    def _set_skills(user: User, wanted: dict[str, str]) -> None:
        kept = {skill.name: skill for skill in user.skills if skill.name in wanted}
        for name, proof_url in wanted.items():
            if name in kept:
                kept[name].proof_url = proof_url
            else:
                kept[name] = UserSkill(name=name, proof_url=proof_url)
        user.skills = list(kept.values())

    def public(self, user_id: UUID, viewer: User | None) -> PublicProfile:
        user = self._uow.user(user_id)
        hidden = self._uow.safety.hidden_from(viewer.id) if viewer else set()
        if user is None or user.id in hidden:
            raise NotFoundError("We can’t find that person.")
        record = Presenter(self._uow, None).record(user)
        work = []
        for membership in self._uow.projects.confirmed_work(user.id):
            project = self._uow.projects.get(membership.project_id)
            if project and project.finished_at:
                work.append(
                    FinishedWork(
                        project_id=project.id,
                        title=project.title,
                        topic=project.topic,
                        role=membership.role.name,
                        credit=membership.credit,
                        finished_at=project.finished_at,
                        rank=project.rank,
                        repo_url=project.repo_url,
                        live_url=project.live_url,
                        confirmed_by=[person(c.user) for c in membership.confirmations],
                    )
                )
        return PublicProfile(
            id=user.id,
            name=user.name,
            status=user.status,
            city=user.city,
            about=user.about,
            level=current_level(user.starting_level, record.finished),
            interests=user.interests,
            languages=user.languages,
            skills=[SkillResponse.model_validate(skill) for skill in user.skills],
            github_login=user.github_login,
            is_mentor=user.is_mentor,
            mentored=self._uow.projects.owned_count(user.id, FINISHED),
            record=record,
            work=work,
            joined_at=user.created_at,
        )

    def _is_admin(self, user: User) -> bool:
        # GitHub vouches for the name. An email address here is only what somebody typed.
        return user.github_id is not None and user.github_login.lower() in self._settings.admins

    def set_mentor(self, admin: User, user_id: UUID, is_mentor: bool) -> None:
        if not self._is_admin(admin):
            raise ForbiddenError("Only an admin can choose mentors.")
        user = self._uow.user(user_id)
        if user is None:
            raise NotFoundError("We can’t find that person.")
        if is_mentor and not user.is_mentor:
            self._uow.notifications.add(
                user_id=user.id,
                text="You’re a mentor now. You can start projects and review finished ones.",
                path="/projects/new",
                now=self._clock.now(),
            )
        user.is_mentor = is_mentor
        self._uow.commit()

    def answer_check(self, user: User, answers: dict[str, int]) -> list[accountability.Question]:
        """Returns the questions to try again. None left means they passed."""
        wrong = accountability.wrong_answers(answers)
        if not wrong and user.accountable_at is None:
            user.accountable_at = self._clock.now()
            self._uow.commit()
        return wrong

    def notifications(self, user: User) -> Sequence[Notification]:
        return self._uow.notifications.latest(user.id)

    def read_notifications(self, user: User) -> None:
        self._uow.notifications.read_all(user.id, self._clock.now())
        self._uow.commit()
