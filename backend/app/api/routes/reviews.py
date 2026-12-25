import secrets
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query

from app.api.dependencies import (
    ActivityServiceDep,
    CurrentUser,
    ProjectServiceDep,
    ReviewServiceDep,
    SettingsDep,
    Viewer,
)
from app.core.errors import NotFoundError
from app.schemas.review import Decision, ReviewDetail, ReviewQueue, ShowcaseCard

router = APIRouter(tags=["reviews"])


@router.get("/showcase")
def read_showcase(
    viewer: Viewer,
    projects: ProjectServiceDep,
    topic: Annotated[str, Query(max_length=60)] = "",
    rank: Annotated[str, Query(max_length=60)] = "",
) -> list[ShowcaseCard]:
    return projects.showcase(viewer, topic, rank)


@router.get("/reviews")
def read_reviews(user: CurrentUser, reviews: ReviewServiceDep) -> ReviewQueue:
    return reviews.queue(user)


@router.get("/reviews/{project_id}")
def read_review(project_id: UUID, user: CurrentUser, reviews: ReviewServiceDep) -> ReviewDetail:
    return reviews.detail(user, project_id)


@router.post("/reviews/{project_id}/take", status_code=204)
def take_review(project_id: UUID, user: CurrentUser, reviews: ReviewServiceDep) -> None:
    reviews.take(user, project_id)


@router.post("/reviews/{project_id}/decision", status_code=204)
def decide_review(
    project_id: UUID, body: Decision, user: CurrentUser, reviews: ReviewServiceDep
) -> None:
    reviews.decide(user, project_id, body)


@router.post("/jobs/daily", include_in_schema=False)
def run_daily_job(
    activity: ActivityServiceDep,
    settings: SettingsDep,
    authorization: Annotated[str, Header()] = "",
) -> dict[str, int]:
    """Started once a day by .github/workflows/daily.yml."""
    token = settings.jobs_token.get_secret_value()
    if not token or not secrets.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise NotFoundError("Not found.")
    return activity.check_all()
