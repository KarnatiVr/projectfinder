from collections.abc import Sequence
from typing import Any

from fastapi import APIRouter

from app.api.dependencies import (
    CurrentUser,
    ProfileServiceDep,
    ProjectServiceDep,
    SafetyServiceDep,
)
from app.domain import accountability
from app.models import Notification
from app.schemas.project import CheckAnswers, Feed, ProjectCard
from app.schemas.user import MeResponse, NotificationResponse, PersonResponse, ProfileUpdate
from app.services.presenter import person

router = APIRouter(prefix="/me", tags=["me"])


@router.get("")
def read_me(user: CurrentUser, profiles: ProfileServiceDep) -> MeResponse:
    return profiles.me(user)


@router.put("")
def update_me(body: ProfileUpdate, user: CurrentUser, profiles: ProfileServiceDep) -> MeResponse:
    return profiles.update(user, body)


@router.get("/feed")
def read_feed(user: CurrentUser, projects: ProjectServiceDep) -> Feed:
    return projects.feed(user)


@router.get("/saved")
def read_saved(user: CurrentUser, projects: ProjectServiceDep) -> list[ProjectCard]:
    return projects.saved(user)


@router.delete("/hidden", status_code=204)
def show_hidden_again(user: CurrentUser, projects: ProjectServiceDep) -> None:
    projects.show_hidden(user)


@router.get("/accountability-check")
def read_check(_: CurrentUser) -> list[dict[str, Any]]:
    """The questions without their answers."""
    return [{"id": q.id, "text": q.text, "options": q.options} for q in accountability.QUESTIONS]


@router.post("/accountability-check")
def answer_check(
    body: CheckAnswers, user: CurrentUser, profiles: ProfileServiceDep
) -> dict[str, Any]:
    wrong = profiles.answer_check(user, body.answers)
    return {"passed": not wrong, "hints": {q.id: q.explanation for q in wrong}}


@router.get("/notifications", response_model=list[NotificationResponse])
def read_notifications(user: CurrentUser, profiles: ProfileServiceDep) -> Sequence[Notification]:
    return profiles.notifications(user)


@router.post("/notifications/read", status_code=204)
def mark_notifications_read(user: CurrentUser, profiles: ProfileServiceDep) -> None:
    profiles.read_notifications(user)


@router.get("/blocked")
def read_blocked(user: CurrentUser, safety: SafetyServiceDep) -> list[PersonResponse]:
    return [person(other) for other in safety.blocked(user)]
