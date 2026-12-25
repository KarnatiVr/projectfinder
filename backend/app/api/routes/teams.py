from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentUser, TeamServiceDep
from app.schemas.project import (
    CheckInCreate,
    CreditUpdate,
    LinkCreate,
    MessageCreate,
    TaskCreate,
    TaskUpdate,
    TeamCard,
    Workspace,
)

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("")
def read_teams(user: CurrentUser, teams: TeamServiceDep) -> list[TeamCard]:
    return teams.mine(user)


@router.get("/{project_id}")
def read_workspace(project_id: UUID, user: CurrentUser, teams: TeamServiceDep) -> Workspace:
    return teams.workspace(user, project_id)


@router.post("/{project_id}/check-ins")
def check_in(
    project_id: UUID, body: CheckInCreate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.check_in(user, project_id, body)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks")
def add_task(
    project_id: UUID, body: TaskCreate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.add_task(user, project_id, body)
    return teams.workspace(user, project_id)


@router.patch("/{project_id}/tasks/{task_id}")
def change_task(
    project_id: UUID, task_id: UUID, body: TaskUpdate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.change_task(user, project_id, task_id, body)
    return teams.workspace(user, project_id)


@router.delete("/{project_id}/tasks/{task_id}")
def remove_task(
    project_id: UUID, task_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.remove_task(user, project_id, task_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/messages")
def send_message(
    project_id: UUID, body: MessageCreate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.send_message(user, project_id, body)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/links")
def add_link(
    project_id: UUID, body: LinkCreate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.add_link(user, project_id, body)
    return teams.workspace(user, project_id)


@router.delete("/{project_id}/links/{link_id}")
def remove_link(
    project_id: UUID, link_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.remove_link(user, project_id, link_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/leave", status_code=204)
def leave_team(project_id: UUID, user: CurrentUser, teams: TeamServiceDep) -> None:
    teams.leave(user, project_id)


@router.post("/{project_id}/members/{membership_id}/reopen-role")
def reopen_role(
    project_id: UUID, membership_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.reopen_role(user, project_id, membership_id)
    return teams.workspace(user, project_id)


@router.put("/{project_id}/credit")
def write_credit(
    project_id: UUID, body: CreditUpdate, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.write_credit(user, project_id, body.credit)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/members/{membership_id}/confirm")
def confirm_credit(
    project_id: UUID, membership_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.confirm_credit(user, project_id, membership_id)
    return teams.workspace(user, project_id)
