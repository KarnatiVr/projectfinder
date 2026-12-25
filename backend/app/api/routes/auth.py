import secrets
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Cookie, Response
from fastapi.responses import RedirectResponse

from app.api.dependencies import (
    SESSION_COOKIE,
    AuthServiceDep,
    ClientAddress,
    EmailSenderDep,
    GitHubServiceDep,
    ProfileServiceDep,
    SessionToken,
    SettingsDep,
    Viewer,
)
from app.core.config import Settings
from app.core.errors import AppError
from app.models import User
from app.schemas.user import (
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    ResetPasswordRequest,
    SignupRequest,
)
from app.services.auth import SignedIn

router = APIRouter(prefix="/auth", tags=["auth"])
GITHUB_STATE = "github_state"


def _start_session(response: Response, settings: Settings, signed_in: SignedIn) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        signed_in.token,
        max_age=settings.session_days * 86_400,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
    )


@router.post("/signup", status_code=201)
def sign_up(
    body: SignupRequest,
    response: Response,
    auth: AuthServiceDep,
    settings: SettingsDep,
    profiles: ProfileServiceDep,
    address: ClientAddress,
) -> MeResponse:
    signed_in = auth.sign_up(
        name=body.name,
        email=body.email,
        mobile=body.mobile,
        password=body.password,
        address=address,
    )
    _start_session(response, settings, signed_in)
    return profiles.me(signed_in.user)


@router.post("/login")
def log_in(
    body: LoginRequest,
    response: Response,
    auth: AuthServiceDep,
    settings: SettingsDep,
    profiles: ProfileServiceDep,
    address: ClientAddress,
) -> MeResponse:
    signed_in = auth.log_in(email=body.email, password=body.password, address=address)
    _start_session(response, settings, signed_in)
    return profiles.me(signed_in.user)


@router.post("/logout", status_code=204)
def log_out(response: Response, auth: AuthServiceDep, session: SessionToken = None) -> None:
    if session:
        auth.log_out(session)
    response.delete_cookie(SESSION_COOKIE)


@router.post("/forgot-password", status_code=202)
def forgot_password(
    body: ForgotPasswordRequest,
    auth: AuthServiceDep,
    emails: EmailSenderDep,
    tasks: BackgroundTasks,
    address: ClientAddress,
) -> None:
    email = auth.request_reset(email=body.email, address=address)
    if email:
        tasks.add_task(emails.send, to=email.to, subject=email.subject, body=email.body)


@router.post("/reset-password")
def reset_password(
    body: ResetPasswordRequest,
    response: Response,
    auth: AuthServiceDep,
    settings: SettingsDep,
    profiles: ProfileServiceDep,
) -> MeResponse:
    signed_in = auth.reset_password(token=body.token, password=body.password)
    _start_session(response, settings, signed_in)
    return profiles.me(signed_in.user)


@router.get("/github", include_in_schema=False)
def go_to_github(github: GitHubServiceDep, settings: SettingsDep) -> RedirectResponse:
    state = secrets.token_urlsafe(24)
    response = RedirectResponse(github.sign_in_url(state), 303)
    # GitHub sends the state back. If it doesn't match this cookie, somebody else started this.
    response.set_cookie(
        GITHUB_STATE,
        state,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        path="/api/auth/github",
    )
    return response


def _setup_page(user: User) -> str:
    return "/profile" if user.onboarded_at else "/welcome"


@router.get("/github/callback", include_in_schema=False)
def back_from_github(
    github: GitHubServiceDep,
    auth: AuthServiceDep,
    settings: SettingsDep,
    viewer: Viewer,
    code: str = "",
    state: str = "",
    expected: Annotated[str, Cookie(alias=GITHUB_STATE)] = "",
) -> RedirectResponse:
    failed_at = "/login" if viewer is None else _setup_page(viewer)
    try:
        if not code or not expected or not secrets.compare_digest(state, expected):
            raise AppError("GitHub sign-in was cancelled or timed out. Try again.")
        user = github.connect(code, viewer)
    except AppError as error:
        response = RedirectResponse(f"{failed_at}?problem={quote(error.message)}", 303)
    else:
        to = "/feed" if viewer is None and user.onboarded_at else _setup_page(user)
        response = RedirectResponse(to, 303)
        if viewer is None:
            _start_session(response, settings, auth.sign_in(user))
    response.delete_cookie(GITHUB_STATE, path="/api/auth/github")
    return response
