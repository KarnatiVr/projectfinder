"""Tests run against a real Postgres, because the queries use Postgres features.

Set TEST_DATABASE_URL to an empty database. Every test wipes it, so never use a real one.
"""

import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response
from pydantic import SecretStr
from sqlalchemy import text

from app.core.config import Settings
from app.core.database import Database
from app.core.errors import AppError
from app.domain.accountability import QUESTIONS
from app.main import create_app
from app.models import Base
from app.services.checks import CommitInfo, RepoInfo, Scan
from app.services.clock import Clock
from app.services.github import GitHubAccount, GitHubRepository

APP_URL = "http://testserver"


class FakeClock(Clock):
    def __init__(self) -> None:
        self._now = datetime(2027, 1, 1, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now

    def advance(self, **by: int) -> None:
        self._now += timedelta(**by)


class Outbox:
    """An EmailSender that keeps what it was asked to send."""

    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []

    def send(self, *, to: str, subject: str, body: str) -> None:
        self.sent.append({"to": to, "subject": subject, "body": body})


class FakeGitHub:
    """Signs in as whoever the code names."""

    def __init__(self) -> None:
        self.accounts = {
            "asha": GitHubAccount(
                id=1,
                login="asha-codes",
                name="Asha",
                email="asha@example.com",
                repositories=(
                    GitHubRepository("https://github.com/asha-codes/shop", "TypeScript"),
                    GitHubRepository("https://github.com/asha-codes/old", "TypeScript"),
                    GitHubRepository("https://github.com/asha-codes/bot", "Python"),
                ),
            ),
            "no-email": GitHubAccount(2, "quiet", "Quiet", "", ()),
        }

    def sign_in_url(self, state: str) -> str:
        return f"https://github.test/authorize?state={state}"

    def account(self, code: str) -> GitHubAccount:
        return self.accounts[code]


class FakeChecks:
    """GitHub, SonarQube and the live site, all under our control."""

    def __init__(self, clock: "FakeClock") -> None:
        self._clock = clock
        self.repos = {"team/map", "team/other"}
        self.merged: dict[str, CommitInfo] = {}
        self.pipeline_result = "success"
        self.scan_result: Scan | None = Scan(1200, "OK", 1, 0, 4, 62.5)
        self.site_opens = True
        self.is_down = False

    def push(self, sha: str, author: str = "", days_ago: int = 0) -> str:
        sha = sha.ljust(40, "0")
        at = self._clock.now() - timedelta(days=days_ago)
        self.merged[sha] = CommitInfo(sha, author, "Work", at)
        return sha

    def repo(self, name: str) -> RepoInfo | None:
        found = next((repo for repo in self.repos if repo.lower() == name.lower()), None)
        return RepoInfo(found, "main") if found else None

    def commit(self, repo: RepoInfo, sha: str) -> CommitInfo | None:
        return next((c for s, c in self.merged.items() if s.startswith(sha)), None)

    def commits(self, name: str, since: datetime) -> list[CommitInfo]:
        if self.is_down:
            raise AppError("GitHub isn’t answering right now.")
        return [commit for commit in self.merged.values() if commit.at >= since]

    def pipeline(self, repo: RepoInfo) -> str:
        return self.pipeline_result

    def scan(self, key: str) -> Scan | None:
        return self.scan_result

    def opens(self, address: str) -> bool:
        return self.site_opens


@pytest.fixture(scope="session")
def settings() -> Settings:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.exit("Set TEST_DATABASE_URL to an empty Postgres database.", returncode=2)
    if "test" not in url.rsplit("/", 1)[-1]:
        pytest.exit("The test database’s name must contain 'test'. Tests wipe it.", returncode=2)
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url=SecretStr(url),
        app_url=APP_URL,
        frontend_dir=Path("does-not-exist"),
    )
    config = Config("alembic.ini")
    config.attributes["url"] = settings.database_url.get_secret_value()
    command.upgrade(config, "head")
    return settings


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def outbox() -> Outbox:
    return Outbox()


@pytest.fixture
def checks(clock: FakeClock) -> FakeChecks:
    return FakeChecks(clock)


@pytest.fixture
def app(
    settings: Settings, clock: FakeClock, outbox: Outbox, checks: FakeChecks
) -> Iterator[FastAPI]:
    database = Database(settings.database_url.get_secret_value())
    tables = ", ".join(Base.metadata.tables)
    with database.engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} CASCADE"))
    database.close()
    app = create_app(settings, clock=clock, email_sender=outbox, github=FakeGitHub(), checks=checks)
    with TestClient(app):
        yield app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


ACCOUNT = {"email": "asha@example.com", "mobile": "9000000000", "password": "correct horse"}
PROFILE: dict[str, Any] = {
    "mobile": "9000000000",
    "status": "Student",
    "city": "Nellore",
    "about": "",
    "hours_per_week": 8,
    "days": [1, 3, 5],
    "languages": ["Telugu", "English"],
    "interests": ["Food"],
    "skills": [{"name": "React", "proof_url": "github.com/someone/project"}],
    "experience": {
        "has_finished_alone": False,
        "has_worked_in_team": False,
        "has_put_live": False,
        "has_been_paid": False,
    },
}
PROJECT: dict[str, Any] = {
    "title": "Street food map",
    "summary": "Find good stalls near you.",
    "topic": "Food",
    "level": "Beginner",
    "weeks": 6,
    "hours_per_week": 6,
    "days": [1, 3, 5],
    "languages": ["Telugu", "English"],
    "requirements": ["Shows stalls on a map", "Search by dish", "Works on a phone"],
    "roles": [{"name": "Frontend", "skills": ["React"]}],
}
RIGHT_ANSWERS = {question.id: question.answer for question in QUESTIONS}


@pytest.fixture
def newcomer(client: TestClient) -> TestClient:
    """Asha, who has an account and nothing else."""
    assert client.post("/api/auth/signup", json={"name": "Asha", **ACCOUNT}).status_code == 201
    return client


def set_mentor(app: FastAPI, user_id: str) -> None:
    with app.state.database.engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET is_mentor = true WHERE id = :id"), {"id": user_id}
        )


class Someone:
    """A person with a finished profile, who can use the app through their own browser."""

    def __init__(self, app: FastAPI, name: str, **profile: Any) -> None:
        self.app = app
        self.http = TestClient(app)
        email = f"{name.lower()}@example.com"
        self.post("/auth/signup", {"name": name, **ACCOUNT, "email": email}, expect=201)
        me = self.put("/me", {**PROFILE, "name": name, **profile})
        self.id: str = me["id"]

    def get(self, path: str, expect: int = 200) -> Any:
        return self._read(self.http.get(f"/api{path}"), expect)

    def post(self, path: str, body: Any = None, expect: int = 204) -> Any:
        return self._read(self.http.post(f"/api{path}", json=body), expect)

    def put(self, path: str, body: Any = None, expect: int = 200) -> Any:
        return self._read(self.http.put(f"/api{path}", json=body), expect)

    def patch(self, path: str, body: Any, expect: int = 200) -> Any:
        return self._read(self.http.patch(f"/api{path}", json=body), expect)

    def delete(self, path: str, expect: int = 204) -> Any:
        return self._read(self.http.delete(f"/api{path}"), expect)

    @staticmethod
    def _read(response: Response, expect: int) -> Any:
        assert response.status_code == expect, response.text
        return response.json() if response.content else None

    def heard(self, words: str) -> bool:
        return any(words in alert["text"] for alert in self.get("/me/notifications"))

    def starts(self, **changes: Any) -> dict[str, Any]:
        """Become a mentor, and start a project."""
        set_mentor(self.app, self.id)
        self.post("/me/accountability-check", {"answers": RIGHT_ANSWERS}, expect=200)
        project: dict[str, Any] = self.post("/projects", {**PROJECT, **changes}, expect=201)
        return project

    def asks(self, project: dict[str, Any], role: int = 0, expect: int = 204) -> Any:
        body = {"role_id": project["open_roles"][role]["id"], "note": "I'd like to help."}
        return self.post(f"/projects/{project['id']}/requests", body, expect=expect)

    def accepts_first(self) -> None:
        request = self.get("/requests")["received"][0]
        self.post(f"/requests/{request['id']}/accept")


Make = Callable[..., Someone]


@pytest.fixture
def make(app: FastAPI) -> Make:
    return lambda name, **profile: Someone(app, name, **profile)


@pytest.fixture
def team(make: Make) -> tuple[Someone, Someone, str]:
    """Ravi's project, with Meera on the team."""
    ravi, meera = make("Ravi"), make("Meera")
    project = ravi.starts()
    meera.asks(project)
    ravi.accepts_first()
    return ravi, meera, project["id"]
