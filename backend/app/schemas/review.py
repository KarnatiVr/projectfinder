from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.fields import Rank, text
from app.schemas.project import RequirementResponse, StepResponse, TaskResponse
from app.schemas.user import PersonResponse


class ReviewCard(BaseModel):
    project_id: UUID
    title: str
    topic: str
    mentor: PersonResponse
    reviewer: PersonResponse | None
    submitted_at: datetime


class ReviewQueue(BaseModel):
    mine: list[ReviewCard]
    free: list[ReviewCard]  # nobody is on these, or nobody answered for days


class Evidence(BaseModel):
    """What our own checks found when the project came in."""

    lines: int
    is_tiny: bool
    gate: str
    bugs: int
    vulnerabilities: int
    smells: int
    coverage: float | None


class Contribution(BaseModel):
    person: PersonResponse
    role: str
    tasks: int
    commits: int


class ReviewDetail(BaseModel):
    project_id: UUID
    title: str
    summary: str
    topic: str
    level: str
    weeks: int
    mentor: PersonResponse
    is_mine: bool
    submitted_at: datetime
    requirements: list[RequirementResponse]
    setup: list[StepResponse]
    tasks: list[TaskResponse]
    team: list[Contribution]
    evidence: Evidence
    earlier_feedback: str


class Decision(BaseModel):
    is_approved: bool
    met: Annotated[list[UUID], Field(max_length=12)]
    rank: Rank | None = None
    feedback: Annotated[str, text(2000)]

    @model_validator(mode="after")
    def approval_needs_a_rank(self) -> "Decision":
        if self.is_approved and self.rank is None:
            raise ValueError("an approved project needs a rank")
        return self


class ShowcaseCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    summary: str
    topic: str
    rank: str
    repo_url: str
    live_url: str
    finished_at: datetime
    team: list[PersonResponse]
    mentor: PersonResponse
