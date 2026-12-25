"""Turns database rows into what the API sends. The only place that decides who sees what."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from app.domain.levels import current_level
from app.domain.matching import Fit, Matcher, Opening, Person
from app.domain.setup import STEPS
from app.models import Project, ProjectRole, Task, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import (
    FitResponse,
    ProjectCard,
    ReasonResponse,
    RequirementResponse,
    RoleResponse,
    StepResponse,
    TaskResponse,
)
from app.schemas.user import PersonResponse, Record


def person(user: User) -> PersonResponse:
    return PersonResponse(id=user.id, name=user.name)


def opening(project: Project) -> Opening:
    return Opening(
        roles=[role.skills for role in project.open_roles],
        topic=project.topic,
        level=project.level,
        hours=project.hours_per_week,
        days=project.days,
        languages=project.languages,
    )


class Presenter:
    """Built for one viewer. Loads what it needs once, however many projects it shows."""

    def __init__(self, uow: UnitOfWork, viewer: User | None) -> None:
        self._uow = uow
        self._viewer = viewer
        self._marks = uow.projects.marks(viewer.id) if viewer else {}
        self._matcher = Matcher(self.as_person(viewer)) if viewer and viewer.onboarded_at else None

    def records(self, users: Iterable[User]) -> dict[UUID, Record]:
        ids = list({user.id for user in users})
        found = self._uow.projects.records(ids) if ids else {}
        return {k: Record(finished=v[0], left_midway=v[1]) for k, v in found.items()}

    def record(self, user: User) -> Record:
        return self.records([user])[user.id]

    def as_person(self, user: User) -> Person:
        return Person(
            skills={skill.name: bool(skill.proof_url) for skill in user.skills},
            level=current_level(user.starting_level, self.record(user).finished),
            hours=user.hours_per_week,
            days=user.days,
            languages=user.languages,
            interests=user.interests,
        )

    def fit(self, project: Project) -> Fit | None:
        """None for visitors, new people without a profile, and people already on the team."""
        if self._matcher is None or self._viewer is None:
            return None
        if project.membership_of(self._viewer.id):
            return None
        return self._matcher.fit(opening(project))

    def card(self, project: Project, fit: Fit | None = None) -> ProjectCard:
        fit = fit or self.fit(project)
        return ProjectCard(
            id=project.id,
            title=project.title,
            summary=project.summary,
            topic=project.topic,
            level=project.level,
            weeks=project.weeks,
            hours_per_week=project.hours_per_week,
            days=sorted(project.days),
            languages=project.languages,
            status=project.status,
            created_at=project.created_at,
            owner=person(project.owner),
            open_roles=[role_response(project, role) for role in project.open_roles],
            team=[person(m.user) for m in project.members],
            fit=fit_response(fit) if fit else None,
            is_saved=self._marks.get(project.id) == "saved",
        )

    def roles(self, project: Project) -> Sequence[RoleResponse]:
        return [role_response(project, role) for role in project.roles]


def role_response(project: Project, role: ProjectRole) -> RoleResponse:
    member = next((m.user for m in project.members if m.role_id == role.id), None)
    return RoleResponse(
        id=role.id, name=role.name, skills=role.skills, member=person(member) if member else None
    )


def fit_response(fit: Fit) -> FitResponse:
    return FitResponse(
        score=fit.score,
        is_strong=fit.is_strong,
        reasons=[ReasonResponse.model_validate(reason) for reason in fit.reasons],
    )


def requirement_responses(project: Project) -> list[RequirementResponse]:
    return [RequirementResponse.model_validate(item) for item in project.requirements]


def step_responses(project: Project) -> list[StepResponse]:
    done = {step.key: step for step in project.steps}
    return [
        StepResponse(
            key=step.key,
            name=step.name,
            needs_link=step.needs_link,
            can_skip=step.can_skip,
            is_done=step.key in done,
            is_skipped=step.key in done and done[step.key].is_skipped,
            url=done[step.key].url if step.key in done else "",
            done_by=person(by) if step.key in done and (by := done[step.key].done_by) else None,
        )
        for step in STEPS
    ]


def task_response(project: Project, task: Task) -> TaskResponse:
    doer = next((m.user for m in project.memberships if m.user_id == task.assignee_id), None)
    is_own = doer is None or not doer.github_login
    is_own = is_own or (
        doer is not None and task.commit_author.lower() == doer.github_login.lower()
    )
    return TaskResponse(
        id=task.id,
        title=task.title,
        details=task.details,
        week=task.week,
        stage=task.stage,
        assignee_id=task.assignee_id,
        commit_sha=task.commit_sha,
        commit_url=f"{project.repo_url}/commit/{task.commit_sha}" if task.commit_sha else "",
        commit_author="" if is_own else task.commit_author or "an unknown account",
        sent_back=task.sent_back,
    )
