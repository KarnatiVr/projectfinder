"""Reading the real services' answers, without calling them."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.core.errors import AppError
from app.services.checks import HttpChecks, RepoInfo

SHA = "a1b2c3d4" * 5
COMMIT = {
    "sha": SHA,
    "author": {"login": "meera-dev"},
    "commit": {"message": "Add map\n\nLong text", "committer": {"date": "2027-01-05T10:00:00Z"}},
}
REPO = RepoInfo("team/map", "main")
Answers = Callable[[dict[str, Any]], HttpChecks]


@pytest.fixture
def answers(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> Answers:
    """Give each address an answer: a status code, or the JSON it returns."""

    def prepare(by_path: dict[str, Any]) -> HttpChecks:
        def get(url: str, **_: Any) -> httpx.Response:
            answer = by_path.get(url.split(".io/api/")[-1].split(".com/repos/")[-1], 404)
            request = httpx.Request("GET", url)
            if isinstance(answer, int):
                return httpx.Response(answer, json={}, request=request)
            return httpx.Response(200, json=answer, request=request)

        monkeypatch.setattr(httpx, "get", get)
        return HttpChecks(settings)

    return prepare


def test_repositories(answers: Answers) -> None:
    found = {"full_name": "team/map", "default_branch": "main", "private": False}
    assert answers({"team/map": found}).repo("team/map") == REPO
    assert answers({"team/map": {**found, "private": True}}).repo("team/map") is None
    assert answers({}).repo("team/map") is None
    with pytest.raises(AppError, match="GitHub isn’t answering"):
        answers({"team/map": 500}).repo("team/map")


def test_only_merged_commits_count(answers: Answers) -> None:
    def commit(status: str) -> Any:
        paths = {
            f"team/map/commits/{SHA}": COMMIT,
            f"team/map/compare/main...{SHA}": {"status": status},
        }
        return answers(paths).commit(REPO, SHA)

    merged = commit("behind")
    assert merged.author == "meera-dev" and merged.message == "Add map"
    assert merged.at == datetime(2027, 1, 5, 10, tzinfo=UTC)
    assert commit("identical")
    assert commit("ahead") is None
    assert commit("diverged") is None
    assert answers({f"team/map/commits/{SHA}": 422}).commit(REPO, SHA) is None


def test_commits_and_an_empty_repository(answers: Answers) -> None:
    since = datetime(2027, 1, 1, tzinfo=UTC)
    anonymous = {**COMMIT, "author": None}
    found = answers({"team/map/commits": [COMMIT, anonymous]}).commits("team/map", since)
    assert [commit.author for commit in found] == ["meera-dev", ""]
    assert answers({"team/map/commits": 409}).commits("team/map", since) == []


@pytest.mark.parametrize(
    ("runs", "result"),
    [
        ([], "none"),
        ([{"status": "in_progress", "conclusion": None}], "running"),
        ([{"status": "completed", "conclusion": "success"}], "success"),
        ([{"status": "completed", "conclusion": "cancelled"}], "failure"),
    ],
)
def test_pipelines(answers: Answers, runs: list[Any], result: str) -> None:
    checks = answers({"team/map/actions/runs": {"workflow_runs": runs}})
    assert checks.pipeline(REPO) == result


def test_scans(answers: Answers) -> None:
    measures = [{"metric": "ncloc", "value": "840"}, {"metric": "bugs", "value": "2"}]
    paths: dict[str, Any] = {
        "measures/component": {"component": {"measures": measures}},
        "qualitygates/project_status": {"projectStatus": {"status": "NONE"}},
    }
    scan = answers(paths).scan("team_map")
    assert scan and (scan.lines, scan.bugs, scan.gate, scan.coverage) == (840, 2, "NONE", None)
    empty = {**paths, "measures/component": {"component": {"measures": []}}}
    assert answers(empty).scan("team_map") is None
    assert answers({"measures/component": 403}).scan("private") is None
