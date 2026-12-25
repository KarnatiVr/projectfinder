"""Looks at a team's work where it lives: GitHub, SonarQube Cloud and the live site.

Everything here reads public information. Tests replace `Checks` with a fake.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from urllib.parse import quote

import httpx

from app.core.config import Settings
from app.core.errors import AppError

logger = logging.getLogger(__name__)
PAGES = 3  # of 100 commits. More than that since yesterday isn't a day's work.


@dataclass(frozen=True)
class RepoInfo:
    name: str  # as GitHub writes it
    main_branch: str


@dataclass(frozen=True)
class CommitInfo:
    sha: str
    author: str  # GitHub name, or empty when the email isn't connected to an account
    message: str
    at: datetime


@dataclass(frozen=True)
class Scan:
    lines: int
    gate: str  # OK, ERROR or NONE (nothing to compare with yet)
    bugs: int
    vulnerabilities: int
    smells: int
    coverage: float | None


class Checks(Protocol):
    def repo(self, name: str) -> RepoInfo | None: ...

    def commit(self, repo: RepoInfo, sha: str) -> CommitInfo | None:
        """None when it doesn't exist or isn't on the main branch."""
        ...

    def commits(self, name: str, since: datetime) -> list[CommitInfo]: ...

    def pipeline(self, repo: RepoInfo) -> str:
        """How the last run on the main branch ended: success, failure, running or none."""
        ...

    def scan(self, key: str) -> Scan | None: ...

    def opens(self, address: str) -> bool: ...


class HttpChecks:
    def __init__(self, settings: Settings) -> None:
        secret = settings.github_client_secret.get_secret_value()
        # Signed with the app's own keys, GitHub allows 5,000 calls an hour instead of 60.
        self._github_auth = (settings.github_client_id, secret) if settings.has_github else None

    def repo(self, name: str) -> RepoInfo | None:
        found = self._github(f"/repos/{name}")
        if found is None or found["private"]:
            return None
        return RepoInfo(found["full_name"], found["default_branch"])

    def commit(self, repo: RepoInfo, sha: str) -> CommitInfo | None:
        found = self._github(f"/repos/{repo.name}/commits/{sha}")
        if found is None:
            return None
        # A commit can exist on a branch or a fork. Only merged work counts.
        branch = quote(repo.main_branch, safe="")
        compared = self._github(f"/repos/{repo.name}/compare/{branch}...{found['sha']}")
        if compared is None or compared["status"] not in ("behind", "identical"):
            return None
        return _commit(found)

    def commits(self, name: str, since: datetime) -> list[CommitInfo]:
        found: list[CommitInfo] = []
        for page in range(1, PAGES + 1):
            params = {"since": since.isoformat(), "per_page": "100", "page": str(page)}
            batch = self._github(f"/repos/{name}/commits", params) or []
            found += [_commit(item) for item in batch]
            if len(batch) < 100:
                break
        return found

    def pipeline(self, repo: RepoInfo) -> str:
        params = {"branch": repo.main_branch, "per_page": "1"}
        found = self._github(f"/repos/{repo.name}/actions/runs", params)
        runs = found["workflow_runs"] if found else []
        if not runs:
            return "none"
        if runs[0]["status"] != "completed":
            return "running"
        return "success" if runs[0]["conclusion"] == "success" else "failure"

    def scan(self, key: str) -> Scan | None:
        metrics = "ncloc,bugs,vulnerabilities,code_smells,coverage"
        found = self._sonar("measures/component", component=key, metricKeys=metrics)
        if found is None:
            return None
        values = {m["metric"]: m.get("value", "0") for m in found["component"]["measures"]}
        if "ncloc" not in values:
            return None  # the project exists, but nothing was scanned
        gate = self._sonar("qualitygates/project_status", projectKey=key)
        return Scan(
            lines=int(values["ncloc"]),
            gate=gate["projectStatus"]["status"] if gate else "NONE",
            bugs=int(values.get("bugs", 0)),
            vulnerabilities=int(values.get("vulnerabilities", 0)),
            smells=int(values.get("code_smells", 0)),
            coverage=float(values["coverage"]) if "coverage" in values else None,
        )

    def opens(self, address: str) -> bool:
        """A sleeping free site needs about a minute to wake up. Redirects aren't followed,
        so a site can't send us somewhere else."""
        try:
            with httpx.stream("GET", address, timeout=75) as response:
                return response.status_code < 400
        except httpx.HTTPError:
            return False

    def _github(self, path: str, params: dict[str, str] | None = None) -> Any:
        return self._read(
            "GitHub",
            f"https://api.github.com{path}",
            params or {},
            auth=self._github_auth,
            headers={"Accept": "application/vnd.github+json"},
        )

    def _sonar(self, path: str, **params: str) -> Any:
        # A private project answers 401 or 403. For us that's the same as not there.
        url = f"https://sonarcloud.io/api/{path}"
        return self._read("SonarQube", url, params, hidden=(401, 403))

    @staticmethod
    def _read(
        who: str, url: str, params: dict[str, str], hidden: tuple[int, ...] = (), **extra: Any
    ) -> Any:
        """None when it isn't there. Anything else that goes wrong is their side, not the team's."""
        try:
            response = httpx.get(url, params=params, timeout=10, **extra)
            # 409: an empty repository. 422: a commit ID GitHub doesn't know.
            if response.status_code in (404, 409, 422, *hidden):
                return None
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("%s check failed: %s", who, error)
            raise AppError(f"{who} isn’t answering right now. Try again in a minute.") from error


def _commit(item: dict[str, Any]) -> CommitInfo:
    commit = item["commit"]
    return CommitInfo(
        sha=item["sha"],
        author=(item.get("author") or {}).get("login", ""),
        message=commit["message"].split("\n")[0][:200],
        at=datetime.fromisoformat(commit["committer"]["date"]),
    )
