"""Builds the objects each request needs. This is the only place services are wired together."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Cookie, Depends, Request

from app.core.config import Settings
from app.core.errors import NotAuthenticatedError, NotFoundError
from app.core.security import PasswordHasher
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.services.activity import ActivityService
from app.services.auth import AuthService
from app.services.checks import Checks
from app.services.clock import Clock
from app.services.email import EmailSender
from app.services.github import GitHubClient, GitHubService
from app.services.profile import ProfileService
from app.services.projects import ProjectService
from app.services.rate_limiter import RateLimiter
from app.services.requests import RequestService
from app.services.reviews import ReviewService
from app.services.safety import SafetyService
from app.services.setup import SetupService
from app.services.teams import TeamService

SESSION_COOKIE = "session"


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_clock(request: Request) -> Clock:
    clock: Clock = request.app.state.clock
    return clock


def get_hasher(request: Request) -> PasswordHasher:
    hasher: PasswordHasher = request.app.state.hasher
    return hasher


def get_email_sender(request: Request) -> EmailSender:
    sender: EmailSender = request.app.state.email_sender
    return sender


def get_checks(request: Request) -> Checks:
    checks: Checks = request.app.state.checks
    return checks


def get_unit_of_work(request: Request) -> Iterator[UnitOfWork]:
    with UnitOfWork(request.app.state.database.session()) as uow:
        yield uow


def get_client_address(request: Request) -> str:
    """Behind a proxy, run uvicorn with --proxy-headers so this is the visitor, not the proxy."""
    return request.client.host if request.client else "unknown"


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
ClockDep = Annotated[Clock, Depends(get_clock)]
UnitOfWorkDep = Annotated[UnitOfWork, Depends(get_unit_of_work)]
EmailSenderDep = Annotated[EmailSender, Depends(get_email_sender)]
ChecksDep = Annotated[Checks, Depends(get_checks)]
ClientAddress = Annotated[str, Depends(get_client_address)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def get_rate_limiter(uow: UnitOfWorkDep, clock: ClockDep) -> RateLimiter:
    return RateLimiter(uow, clock)


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]


def get_auth_service(
    uow: UnitOfWorkDep,
    settings: SettingsDep,
    clock: ClockDep,
    limiter: RateLimiterDep,
    hasher: Annotated[PasswordHasher, Depends(get_hasher)],
) -> AuthService:
    return AuthService(uow, settings, hasher, limiter, clock)


def get_github_service(request: Request, uow: UnitOfWorkDep) -> GitHubService:
    client: GitHubClient | None = request.app.state.github
    if client is None:
        raise NotFoundError("GitHub sign-in isn’t set up yet.")
    return GitHubService(uow, client)


def get_profile_service(
    uow: UnitOfWorkDep, settings: SettingsDep, clock: ClockDep
) -> ProfileService:
    return ProfileService(uow, settings, clock)


def get_project_service(
    uow: UnitOfWorkDep, settings: SettingsDep, clock: ClockDep
) -> ProjectService:
    return ProjectService(uow, settings, clock)


def get_request_service(
    uow: UnitOfWorkDep, settings: SettingsDep, clock: ClockDep
) -> RequestService:
    return RequestService(uow, settings, clock)


def get_team_service(uow: UnitOfWorkDep, checks: ChecksDep, clock: ClockDep) -> TeamService:
    return TeamService(uow, checks, clock)


TeamServiceDep = Annotated[TeamService, Depends(get_team_service)]


def get_setup_service(
    uow: UnitOfWorkDep, teams: TeamServiceDep, checks: ChecksDep, clock: ClockDep
) -> SetupService:
    return SetupService(uow, teams, checks, clock)


def get_review_service(
    uow: UnitOfWorkDep, teams: TeamServiceDep, checks: ChecksDep, clock: ClockDep
) -> ReviewService:
    return ReviewService(uow, teams, checks, clock)


def get_activity_service(uow: UnitOfWorkDep, checks: ChecksDep, clock: ClockDep) -> ActivityService:
    return ActivityService(uow, checks, clock)


def get_safety_service(uow: UnitOfWorkDep, settings: SettingsDep, clock: ClockDep) -> SafetyService:
    return SafetyService(uow, settings, clock)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
GitHubServiceDep = Annotated[GitHubService, Depends(get_github_service)]
ProfileServiceDep = Annotated[ProfileService, Depends(get_profile_service)]
ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
RequestServiceDep = Annotated[RequestService, Depends(get_request_service)]
SetupServiceDep = Annotated[SetupService, Depends(get_setup_service)]
ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]
ActivityServiceDep = Annotated[ActivityService, Depends(get_activity_service)]
SafetyServiceDep = Annotated[SafetyService, Depends(get_safety_service)]


def get_current_user(auth: AuthServiceDep, session: SessionToken = None) -> User:
    return auth.current_user(session)


def get_viewer(auth: AuthServiceDep, session: SessionToken = None) -> User | None:
    """For pages that visitors can see too."""
    try:
        return auth.current_user(session)
    except NotAuthenticatedError:
        return None


CurrentUser = Annotated[User, Depends(get_current_user)]
Viewer = Annotated[User | None, Depends(get_viewer)]
