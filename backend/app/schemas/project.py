from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.fields import (
    Days,
    Hours,
    Languages,
    Level,
    RoleName,
    Skill,
    Topic,
    WebLink,
    text,
)
from app.schemas.user import PersonResponse, Record, SkillResponse

Skills = Annotated[list[Skill], Field(min_length=1, max_length=3)]
Stage = Literal["todo", "doing", "done"]
Week = Annotated[int, Field(ge=1, le=26)]


class RoleInput(BaseModel):
    name: RoleName
    skills: Skills


class ProjectCreate(BaseModel):
    title: Annotated[str, text(90)]
    summary: Annotated[str, text(1200)]
    topic: Topic
    level: Level
    weeks: Annotated[int, Field(ge=1, le=26)]
    hours_per_week: Hours
    days: Days
    languages: Languages
    # What has to work before it counts as finished. The reviewer ticks these one by one.
    requirements: Annotated[list[Annotated[str, text(300)]], Field(min_length=3, max_length=12)]
    roles: Annotated[list[RoleInput], Field(min_length=1, max_length=6)]


class RoleResponse(BaseModel):
    id: UUID
    name: str
    skills: list[str]
    member: PersonResponse | None


class ReasonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    text: str
    points: int
    out_of: int
    is_met: bool


class FitResponse(BaseModel):
    score: int
    is_strong: bool
    reasons: list[ReasonResponse]


class ProjectCard(BaseModel):
    id: UUID
    title: str
    summary: str
    topic: str
    level: str
    weeks: int
    hours_per_week: int
    days: list[int]
    languages: list[str]
    status: str
    created_at: datetime
    owner: PersonResponse
    open_roles: list[RoleResponse]
    team: list[PersonResponse]
    fit: FitResponse | None  # None for visitors and for people already on the team
    is_saved: bool


class RequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    is_met: bool


class ProjectDetail(ProjectCard):
    requirements: list[RequirementResponse]
    rank: str
    repo_url: str
    live_url: str
    roles: list[RoleResponse]
    owner_record: Record
    my_place: Literal["visitor", "none", "pending", "member", "owner"]
    my_request_id: UUID | None


class Feed(BaseModel):
    """A person's own feed. Each project appears once, in the best place for it."""

    top: ProjectCard | None
    strong: list[ProjectCard]
    interests: list[ProjectCard]
    one_change: list[ProjectCard]
    hidden: int


class JoinRequestCreate(BaseModel):
    role_id: UUID
    note: Annotated[str, text(600)]


class Applicant(BaseModel):
    id: UUID
    name: str
    status: str
    city: str
    level: str
    github_login: str
    skills: list[SkillResponse]
    record: Record


class ReceivedRequest(BaseModel):
    id: UUID
    project_id: UUID
    project_title: str
    role: str
    note: str
    created_at: datetime
    applicant: Applicant
    fit: FitResponse


class SentRequest(BaseModel):
    id: UUID
    project_id: UUID
    project_title: str
    role: str
    status: str
    created_at: datetime


class Requests(BaseModel):
    received: list[ReceivedRequest]
    sent: list[SentRequest]


class TeamCard(BaseModel):
    id: UUID
    title: str
    status: str
    role: str
    team: list[PersonResponse]
    needs_check_in: bool


class CheckInCreate(BaseModel):
    done: Annotated[str, text(500)]
    next_up: Annotated[str, text(500)]
    blocker: Annotated[str, text(500, required=False)] = ""


class CheckInResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    week: int
    done: str
    next_up: str
    blocker: str
    created_at: datetime


class MemberResponse(BaseModel):
    id: UUID  # of the membership
    person: PersonResponse
    role: str
    is_owner: bool
    is_me: bool
    joined_at: datetime
    trial_ends_at: datetime | None  # None once the trial is over, and for the owner
    is_quiet: bool
    needs_check_in: bool
    last_check_in: CheckInResponse | None
    credit: str
    confirmed_by: list[PersonResponse]


class TaskInput(BaseModel):
    title: Annotated[str, text(200)]
    details: Annotated[str, text(1000, required=False)] = ""
    week: Week
    assignee_id: UUID | None = None


class TaskFinish(BaseModel):
    commit: Annotated[str, text(300)]


class TaskSendBack(BaseModel):
    note: Annotated[str, text(400)]


class TaskResponse(BaseModel):
    id: UUID
    title: str
    details: str
    week: int
    stage: Stage
    assignee_id: UUID | None
    commit_sha: str
    commit_url: str
    commit_author: str  # when it isn't the person who did the task, otherwise empty
    sent_back: str


class StepInput(BaseModel):
    url: Annotated[WebLink, Field()] = ""
    skip: bool = False


class StepResponse(BaseModel):
    key: str
    name: str
    needs_link: bool
    can_skip: bool
    is_done: bool
    is_skipped: bool
    url: str
    done_by: PersonResponse | None


class DayActivity(BaseModel):
    day: date
    commits: int


class Activity(BaseModel):
    """What the team put on its main branch lately."""

    days: list[DayActivity]  # oldest first, today last
    by_person: dict[UUID, int]  # commits in those days
    last_commit_at: datetime | None
    checked_at: datetime | None
    is_quiet: bool


class ReviewResponse(BaseModel):
    id: UUID
    reviewer: PersonResponse | None
    submitted_at: datetime
    decided_at: datetime | None
    is_approved: bool
    feedback: str


class MessageCreate(BaseModel):
    text: Annotated[str, text(2000)]


class MessageResponse(BaseModel):
    id: UUID
    person: PersonResponse
    text: str
    created_at: datetime


class LinkCreate(BaseModel):
    label: Annotated[str, text(60)]
    url: Annotated[WebLink, Field(min_length=1)]


class LinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    label: str
    url: str


class CreditUpdate(BaseModel):
    credit: Annotated[str, text(400)]


class Workspace(BaseModel):
    project: ProjectCard
    is_owner: bool
    week: int  # of the project, from 1
    shared_days: list[int]
    can_leave_freely: bool
    requirements: list[RequirementResponse]
    setup: list[StepResponse]
    activity: Activity
    submit_problem: str  # what is left before it can go to review, or empty
    review: ReviewResponse | None  # the latest round
    members: list[MemberResponse]
    tasks: list[TaskResponse]
    messages: list[MessageResponse]
    links: list[LinkResponse]


class CheckAnswers(BaseModel):
    answers: Annotated[dict[str, int], Field(max_length=20)]
