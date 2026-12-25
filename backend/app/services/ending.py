from datetime import datetime

from app.models import Project
from app.models.project import FINISHED
from app.repositories.unit_of_work import UnitOfWork


def end_project(uow: UnitOfWork, project: Project, status: str, news: str, now: datetime) -> None:
    """Finish or close a project, and tell the team and everybody who was waiting."""
    project.status = status
    if status == FINISHED:
        project.finished_at = now
    path = f"/team/{project.id}" if status == FINISHED else "/feed"
    for member in project.builders:
        uow.notifications.add(user_id=member.user_id, text=news, path=path, now=now)
    for request in uow.requests.pending_for_project(project.id):
        request.status = "declined"
        uow.notifications.add(
            user_id=request.user_id,
            text=f"{project.title} is no longer looking for people.",
            path="/feed",
            now=now,
        )
