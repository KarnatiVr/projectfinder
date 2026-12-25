"""Builds the app. Run with `uvicorn app.main:create_app --factory`."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.middleware import RequestGuard
from app.api.routes import auth, health, me, people, projects, reviews, teams
from app.core.config import Settings, get_settings
from app.core.database import Database
from app.core.errors import AppError
from app.core.security import PasswordHasher
from app.services.checks import Checks, HttpChecks
from app.services.clock import Clock
from app.services.email import EmailSender, build_email_sender
from app.services.github import GitHubClient, HttpGitHubClient

logger = logging.getLogger(__name__)

FIELD_MESSAGES = {
    "email": "Enter a full email address.",
    "password": "Use a password of 8 to 200 characters.",
    "name": "Enter your name, up to 80 characters.",
    "mobile": "Enter a 10-digit Indian mobile number.",
    "proof_url": "Enter a full web address, such as github.com/you/project.",
    "url": "Enter a full web address, such as github.com/you/project.",
    "title": "Give it a title.",
    "summary": "Describe the project, up to 1,200 characters.",
    "note": "Write a short note, up to 600 characters.",
    "status": "Choose what you do right now.",
    "days": "Pick at least one day.",
    "languages": "Pick at least one language.",
    "interests": "Pick at least one interest.",
    "skills": "Pick at least one skill.",
    "requirements": "Write at least 3 requirements, up to 300 characters each.",
    "commit": "Paste the commit ID.",
    "feedback": "Write feedback for the team, up to 2,000 characters.",
    "rank": "Choose a rank.",
    "roles": "Add at least one role you need.",
    "weeks": "Choose between 1 and 26 weeks.",
    "hours_per_week": "Choose between 1 and 40 hours a week.",
    "text": "Write a message, up to 2,000 characters.",
    "credit": "Write what you did, up to 400 characters.",
}


def create_app(
    settings: Settings | None = None,
    *,
    clock: Clock | None = None,
    email_sender: EmailSender | None = None,
    github: GitHubClient | None = None,
    checks: Checks | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings.database_url.get_secret_value())

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        database.close()

    docs = None if settings.is_production else "/api/docs"
    app = FastAPI(
        title="Karma Sphere",
        lifespan=lifespan,
        docs_url=docs,
        openapi_url=docs and "/api/openapi.json",
    )
    app.state.settings = settings
    app.state.database = database
    app.state.clock = clock or Clock()
    app.state.hasher = PasswordHasher()
    app.state.email_sender = email_sender or build_email_sender(settings)
    app.state.github = github or (HttpGitHubClient(settings) if settings.has_github else None)

    app.state.checks = checks or HttpChecks(settings)

    app.add_middleware(BaseHTTPMiddleware, dispatch=RequestGuard(settings.app_url))
    _add_error_handlers(app)

    api = APIRouter(prefix="/api")
    for route in (health, auth, me, people, projects, teams, reviews):
        api.include_router(route.router)
    app.include_router(api)

    if settings.frontend_dir.is_dir():
        _serve_frontend(app, settings.frontend_dir.resolve())
    return app


def _add_error_handlers(app: FastAPI) -> None:
    """Every error leaves as {"error": "a sentence for people"}."""

    @app.exception_handler(AppError)
    async def expected(_: Request, error: AppError) -> JSONResponse:
        return JSONResponse({"error": error.message}, error.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
        where = [str(part) for part in error.errors()[0]["loc"]]
        known = (FIELD_MESSAGES[part] for part in reversed(where) if part in FIELD_MESSAGES)
        message = next(known, "Something in that request isn’t valid.")
        return JSONResponse({"error": message}, 422)

    @app.exception_handler(Exception)
    async def unexpected(_: Request, error: Exception) -> JSONResponse:
        logger.error("Unexpected error", exc_info=error)
        return JSONResponse({"error": "Something went wrong on our side. Try again."}, 500)


def _serve_frontend(app: FastAPI, folder: Path) -> None:
    """Serve the built React app. Unknown paths get index.html, and React Router takes over."""
    app.mount("/assets", StaticFiles(directory=folder / "assets"), name="assets")
    index = folder / "index.html"
    # Looked up by name, so a path can never reach outside the folder.
    files = {file.name: file for file in folder.iterdir() if file.is_file()}

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str) -> FileResponse:
        if path.startswith("api/"):
            return JSONResponse({"error": "Not found."}, 404)  # type: ignore[return-value]
        return FileResponse(files.get(path, index), headers={"Cache-Control": "no-cache"})
