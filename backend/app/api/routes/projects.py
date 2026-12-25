from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import (
    CurrentUser,
    ProjectServiceDep,
    RateLimiterDep,
    RequestServiceDep,
    Viewer,
)
from app.repositories.projects import Search
from app.schemas.project import (
    JoinRequestCreate,
    ProjectCard,
    ProjectCreate,
    ProjectDetail,
    Requests,
)
from app.services.rate_limiter import Limit

router = APIRouter(tags=["projects"])
NEW_PROJECTS = Limit("project", 5)
JOIN_REQUESTS = Limit("join", 20)
Word = Annotated[str, Query(max_length=60)]


@router.get("/projects")
def search_projects(
    viewer: Viewer,
    projects: ProjectServiceDep,
    text: Annotated[str, Query(max_length=100)] = "",
    role: Word = "",
    topic: Word = "",
    level: Word = "",
    language: Word = "",
    max_hours: Annotated[int, Query(ge=0, le=40)] = 0,
) -> list[ProjectCard]:
    return projects.search(Search(text, role, topic, level, language, max_hours), viewer)


@router.post("/projects", status_code=201)
def create_project(
    body: ProjectCreate, user: CurrentUser, projects: ProjectServiceDep, limiter: RateLimiterDep
) -> ProjectDetail:
    limiter.hit(NEW_PROJECTS, str(user.id))
    return projects.create(user, body)


@router.get("/projects/{project_id}")
def read_project(project_id: UUID, viewer: Viewer, projects: ProjectServiceDep) -> ProjectDetail:
    return projects.detail(project_id, viewer)


@router.put("/projects/{project_id}/mark/{kind}", status_code=204)
def mark_project(
    project_id: UUID,
    kind: Literal["saved", "hidden"],
    user: CurrentUser,
    projects: ProjectServiceDep,
) -> None:
    projects.mark(user, project_id, kind)


@router.delete("/projects/{project_id}/mark", status_code=204)
def unmark_project(project_id: UUID, user: CurrentUser, projects: ProjectServiceDep) -> None:
    projects.unmark(user, project_id)


@router.post("/projects/{project_id}/finish", status_code=204)
def finish_project(project_id: UUID, user: CurrentUser, projects: ProjectServiceDep) -> None:
    projects.finish(user, project_id)


@router.post("/projects/{project_id}/close", status_code=204)
def close_project(project_id: UUID, user: CurrentUser, projects: ProjectServiceDep) -> None:
    projects.close(user, project_id)


@router.post("/projects/{project_id}/requests", status_code=204)
def ask_to_join(
    project_id: UUID,
    body: JoinRequestCreate,
    user: CurrentUser,
    requests: RequestServiceDep,
    limiter: RateLimiterDep,
) -> None:
    limiter.hit(JOIN_REQUESTS, str(user.id))
    requests.ask(user, project_id, body)


@router.get("/requests")
def read_requests(user: CurrentUser, requests: RequestServiceDep) -> Requests:
    return requests.all_for(user)


@router.post("/requests/{request_id}/accept", status_code=204)
def accept_request(request_id: UUID, user: CurrentUser, requests: RequestServiceDep) -> None:
    requests.accept(user, request_id)


@router.post("/requests/{request_id}/decline", status_code=204)
def decline_request(request_id: UUID, user: CurrentUser, requests: RequestServiceDep) -> None:
    requests.decline(user, request_id)


@router.post("/requests/{request_id}/withdraw", status_code=204)
def withdraw_request(request_id: UUID, user: CurrentUser, requests: RequestServiceDep) -> None:
    requests.withdraw(user, request_id)
