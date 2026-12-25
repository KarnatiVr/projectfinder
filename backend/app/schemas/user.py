from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.schemas.fields import (
    Days,
    Hours,
    Languages,
    Name,
    Skill,
    Status,
    Topic,
    WebLink,
    text,
)

Password = Annotated[str, Field(min_length=8, max_length=200)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Mobile = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[6-9]\d{9}$")]


class SignupRequest(BaseModel):
    name: Name
    email: Email
    mobile: Mobile
    password: Password


class LoginRequest(BaseModel):
    email: Email
    password: Annotated[str, Field(max_length=200)]


class ForgotPasswordRequest(BaseModel):
    email: Email


class ResetPasswordRequest(BaseModel):
    token: Annotated[str, Field(max_length=200)]
    password: Password


class SkillInput(BaseModel):
    name: Skill
    proof_url: WebLink = ""


class ExperienceInput(BaseModel):
    has_finished_alone: bool
    has_worked_in_team: bool
    has_put_live: bool
    has_been_paid: bool


class ProfileUpdate(BaseModel):
    name: Name
    mobile: Mobile
    status: Status
    city: Annotated[str, text(80, required=False)] = ""
    about: Annotated[str, text(600, required=False)] = ""
    hours_per_week: Hours
    days: Days
    languages: Languages
    interests: Annotated[list[Topic], Field(min_length=1, max_length=12)]
    skills: Annotated[list[SkillInput], Field(min_length=1, max_length=15)]
    experience: ExperienceInput | None = None  # only read the first time

    @model_validator(mode="after")
    def skills_appear_once(self) -> "ProfileUpdate":
        if len({skill.name for skill in self.skills}) != len(self.skills):
            raise ValueError("a skill is listed twice")
        return self


class SkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    proof_url: str


class Record(BaseModel):
    """What somebody's time on Karma Sphere shows."""

    finished: int
    left_midway: int


class MeResponse(BaseModel):
    """Everything about the signed-in person, including what only they may see."""

    id: UUID
    name: str
    email: str
    mobile: str
    status: str
    city: str
    about: str
    level: str
    hours_per_week: int
    days: list[int]
    languages: list[str]
    interests: list[str]
    skills: list[SkillResponse]
    github_login: str
    is_onboarded: bool
    is_accountable: bool
    is_mentor: bool
    is_admin: bool
    start_problem: str  # why a mentor can't start a project yet, or empty
    can_join: bool
    join_problem: str
    record: Record
    unread: int
    requests_waiting: int
    reviews_waiting: int


class PersonResponse(BaseModel):
    id: UUID
    name: str


class FinishedWork(BaseModel):
    project_id: UUID
    title: str
    topic: str
    role: str
    credit: str
    finished_at: datetime
    rank: str
    repo_url: str
    live_url: str
    confirmed_by: list[PersonResponse]


class PublicProfile(BaseModel):
    """What anyone can see. Never add the email or mobile number here."""

    id: UUID
    name: str
    status: str
    city: str
    about: str
    level: str
    interests: list[str]
    languages: list[str]
    skills: list[SkillResponse]
    github_login: str
    is_mentor: bool
    mentored: int  # finished projects they led
    record: Record
    work: list[FinishedWork]
    joined_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    path: str
    created_at: datetime
    read_at: datetime | None


class ReportRequest(BaseModel):
    reason: Annotated[str, text(60)]
    details: Annotated[str, text(1000, required=False)] = ""
