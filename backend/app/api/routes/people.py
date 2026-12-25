from typing import Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.dependencies import (
    CurrentUser,
    EmailSenderDep,
    ProfileServiceDep,
    RateLimiterDep,
    SafetyServiceDep,
    SettingsDep,
    Viewer,
)
from app.domain import catalog
from app.schemas.user import PublicProfile, ReportRequest
from app.services.rate_limiter import Limit

router = APIRouter(tags=["people"])
REPORTS_PER_PERSON = Limit("report", 10)


@router.get("/catalog")
def read_catalog(settings: SettingsDep) -> dict[str, Any]:
    """Every list of choices, and which optional parts are switched on."""
    return {
        "levels": catalog.LEVELS,
        "statuses": catalog.STATUSES,
        "ranks": catalog.RANKS,
        "roles": catalog.ROLES,
        "topics": catalog.TOPICS,
        "languages": catalog.LANGUAGES,
        "skills": catalog.SKILLS,
        "has_github": settings.has_github,
        "has_email": settings.has_email,
    }


@router.get("/people/{user_id}")
def read_person(user_id: UUID, viewer: Viewer, profiles: ProfileServiceDep) -> PublicProfile:
    return profiles.public(user_id, viewer)


@router.put("/people/{user_id}/mentor", status_code=204)
def make_mentor(user_id: UUID, user: CurrentUser, profiles: ProfileServiceDep) -> None:
    profiles.set_mentor(user, user_id, is_mentor=True)


@router.delete("/people/{user_id}/mentor", status_code=204)
def remove_mentor(user_id: UUID, user: CurrentUser, profiles: ProfileServiceDep) -> None:
    profiles.set_mentor(user, user_id, is_mentor=False)


@router.put("/people/{user_id}/block", status_code=204)
def block_person(user_id: UUID, user: CurrentUser, safety: SafetyServiceDep) -> None:
    safety.block(user, user_id)


@router.delete("/people/{user_id}/block", status_code=204)
def unblock_person(user_id: UUID, user: CurrentUser, safety: SafetyServiceDep) -> None:
    safety.unblock(user, user_id)


@router.post("/people/{user_id}/report", status_code=204)
def report_person(
    user_id: UUID,
    body: ReportRequest,
    user: CurrentUser,
    safety: SafetyServiceDep,
    limiter: RateLimiterDep,
    emails: EmailSenderDep,
    tasks: BackgroundTasks,
) -> None:
    limiter.hit(REPORTS_PER_PERSON, str(user.id))
    email = safety.report(user, user_id, body)
    if email:
        tasks.add_task(emails.send, to=email.to, subject=email.subject, body=email.body)
