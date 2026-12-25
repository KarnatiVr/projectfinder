from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import (
    CurrentUser,
    RateLimiterDep,
    ReviewServiceDep,
    SetupServiceDep,
    TeamServiceDep,
)
from app.schemas.project import (
    CheckInCreate,
    CreditUpdate,
    LinkCreate,
    MessageCreate,
    StepInput,
    TaskFinish,
    TaskInput,
    TaskSendBack,
    TeamCard,
    Workspace,
)
from app.services.rate_limiter import Limit

router = APIRouter(prefix="/teams", tags=["teams"])
# Each of these makes us call GitHub, SonarQube or the team's own site.
OUTSIDE_CHECKS = Limit("check", 60)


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


@router.put("/{project_id}/setup/{key}")
def finish_step(
    project_id: UUID,
    key: str,
    body: StepInput,
    user: CurrentUser,
    setup: SetupServiceDep,
    teams: TeamServiceDep,
    limiter: RateLimiterDep,
) -> Workspace:
    limiter.hit(OUTSIDE_CHECKS, str(user.id))
    setup.finish_step(user, project_id, key, body)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/activity")
def refresh_activity(project_id: UUID, user: CurrentUser, teams: TeamServiceDep) -> Workspace:
    teams.refresh_activity(user, project_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/submit")
def submit_project(
    project_id: UUID,
    user: CurrentUser,
    reviews: ReviewServiceDep,
    teams: TeamServiceDep,
    limiter: RateLimiterDep,
) -> Workspace:
    limiter.hit(OUTSIDE_CHECKS, str(user.id))
    reviews.submit(user, project_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks")
def add_task(
    project_id: UUID, body: TaskInput, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.add_task(user, project_id, body)
    return teams.workspace(user, project_id)


@router.put("/{project_id}/tasks/{task_id}")
def change_task(
    project_id: UUID, task_id: UUID, body: TaskInput, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.change_task(user, project_id, task_id, body)
    return teams.workspace(user, project_id)


@router.delete("/{project_id}/tasks/{task_id}")
def remove_task(
    project_id: UUID, task_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.remove_task(user, project_id, task_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks/{task_id}/pick-up")
def pick_up_task(
    project_id: UUID, task_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.pick_up_task(user, project_id, task_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks/{task_id}/put-back")
def put_back_task(
    project_id: UUID, task_id: UUID, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.put_back_task(user, project_id, task_id)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks/{task_id}/finish")
def finish_task(
    project_id: UUID,
    task_id: UUID,
    body: TaskFinish,
    user: CurrentUser,
    teams: TeamServiceDep,
    limiter: RateLimiterDep,
) -> Workspace:
    limiter.hit(OUTSIDE_CHECKS, str(user.id))
    teams.finish_task(user, project_id, task_id, body)
    return teams.workspace(user, project_id)


@router.post("/{project_id}/tasks/{task_id}/send-back")
def send_back_task(
    project_id: UUID, task_id: UUID, body: TaskSendBack, user: CurrentUser, teams: TeamServiceDep
) -> Workspace:
    teams.send_back_task(user, project_id, task_id, body)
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
