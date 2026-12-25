"""From an empty team space to a reviewed project in the showcase."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.services.checks import Scan
from tests.conftest import FakeChecks, FakeClock, Make, Someone, set_mentor
from tests.test_teams import Team, member

LINKS = {
    "repo": "github.com/team/map",
    "scan": "https://sonarcloud.io/summary/overall?id=team_map",
    "live": "map.onrender.com",
}
STEPS = ("repo", "local", "protect", "pipeline", "scan", "database", "live")


def set_up(person: Someone, project: str) -> dict[str, Any]:
    space: dict[str, Any] = {}
    for key in STEPS:
        space = person.put(f"/teams/{project}/setup/{key}", {"url": LINKS.get(key, "")})
    return space


def add_task(mentor: Someone, project: str, title: str = "Map", who: str | None = None) -> str:
    body = {"title": title, "details": "Pins for each stall.", "week": 1, "assignee_id": who}
    space = mentor.post(f"/teams/{project}/tasks", body, expect=200)
    return next(t["id"] for t in space["tasks"] if t["title"] == title)


def finish(person: Someone, project: str, task: str, commit: str, expect: int = 200) -> Any:
    path = f"/teams/{project}/tasks/{task}"
    person.post(f"{path}/pick-up", expect=200)
    return person.post(f"{path}/finish", {"commit": commit}, expect=expect)


@pytest.fixture
def ready(team: Team, checks: FakeChecks) -> Team:
    """Set up, with every task finished."""
    ravi, meera, project = team
    set_up(meera, project)
    finish(meera, project, add_task(ravi, project), checks.push("abc1234"))
    return team


@pytest.fixture
def reviewer(make: Make) -> Someone:
    farida = make("Farida")
    set_mentor(farida.app, farida.id)
    return farida


def requirement_ids(review: dict[str, Any]) -> list[str]:
    return [requirement["id"] for requirement in review["requirements"]]


# Setup


def test_the_team_does_the_setup_and_we_check_it(team: Team, checks: FakeChecks) -> None:
    ravi, meera, project = team
    path = f"/teams/{project}/setup"
    assert not any(step["is_done"] for step in meera.get(f"/teams/{project}")["setup"])
    ravi.put(f"{path}/repo", {"url": LINKS["repo"]}, expect=403)
    meera.put(f"{path}/pipeline", {}, expect=400)  # no repository yet
    meera.put(f"{path}/repo", {"url": "github.com/team/private"}, expect=400)
    meera.put(f"{path}/repo", {"url": "gitlab.com/team/map"}, expect=400)
    meera.put(f"{path}/repo", {"url": "GitHub.com/Team/Map"})
    for result in ("none", "running", "failure"):
        checks.pipeline_result = result
        meera.put(f"{path}/pipeline", {}, expect=400)
    checks.pipeline_result = "success"
    checks.scan_result = None
    meera.put(f"{path}/scan", {"url": LINKS["scan"]}, expect=400)
    checks.scan_result = Scan(900, "NONE", 0, 0, 0, None)
    checks.site_opens = False
    meera.put(f"{path}/live", {"url": LINKS["live"]}, expect=400)
    meera.put(f"{path}/live", {"url": "http://localhost:8000"}, expect=422)
    checks.site_opens = True
    meera.put(f"{path}/live", {"skip": True}, expect=400)
    meera.put(f"{path}/database", {"skip": True})
    meera.put(f"{path}/unknown", {}, expect=404)
    space = set_up(meera, project)
    assert all(step["is_done"] for step in space["setup"])
    assert space["setup"][0]["url"] == "https://github.com/team/map"
    assert space["setup"][0]["done_by"]["name"] == "Meera"


def test_two_teams_cannot_hand_in_the_same_repository(team: Team, make: Make) -> None:
    ravi, meera, project = team
    meera.put(f"/teams/{project}/setup/repo", {"url": LINKS["repo"]})
    other = ravi.starts()
    arjun = make("Arjun")
    arjun.asks(other)
    ravi.accepts_first()
    arjun.put(f"/teams/{other['id']}/setup/repo", {"url": "github.com/TEAM/map"}, expect=409)


# Tasks


def test_the_mentor_writes_tasks_and_the_team_picks_them_up(team: Team, make: Make) -> None:
    ravi, meera, project = team
    path = f"/teams/{project}/tasks"
    body = {"title": "Map", "week": 1}
    meera.post(path, body, expect=403)
    ravi.post(path, {**body, "week": 9}, expect=400)
    ravi.post(path, {**body, "assignee_id": ravi.id}, expect=400)
    task = add_task(ravi, project)
    meera.put(f"{path}/{task}", body, expect=403)
    meera.delete(f"{path}/{task}", expect=403)
    ravi.post(f"{path}/{task}/pick-up", expect=403)
    make("Arjun").post(f"{path}/{task}/pick-up", expect=404)

    space = meera.post(f"{path}/{task}/pick-up", expect=200)
    assert space["tasks"][0]["stage"] == "doing"
    assert space["tasks"][0]["assignee_id"] == meera.id
    space = meera.post(f"{path}/{task}/put-back", expect=200)
    assert space["tasks"][0]["stage"] == "todo" and space["tasks"][0]["assignee_id"] is None

    ravi.put(f"{path}/{task}", {**body, "assignee_id": meera.id})
    assert meera.heard("new task")
    assert ravi.delete(f"{path}/{task}", expect=200)["tasks"] == []


def test_a_task_is_finished_with_a_merged_commit(team: Team, checks: FakeChecks) -> None:
    ravi, meera, project = team
    task = add_task(ravi, project)
    path = f"/teams/{project}/tasks/{task}"
    meera.post(f"{path}/finish", {"commit": "abc1234"}, expect=409)  # not picked up
    sha = checks.push("abc1234")
    assert "repository" in finish(meera, project, task, "abc1234", expect=400)["error"]
    meera.put(f"/teams/{project}/setup/repo", {"url": LINKS["repo"]})
    meera.post(f"{path}/finish", {"commit": "all done"}, expect=400)
    unmerged = meera.post(f"{path}/finish", {"commit": "fffffff"}, expect=400)
    assert "main branch" in unmerged["error"]

    done = meera.post(f"{path}/finish", {"commit": "abc1234"}, expect=200)["tasks"][0]
    assert done["stage"] == "done"
    assert done["commit_url"] == f"https://github.com/team/map/commit/{sha}"

    # The same commit can't finish a second task, and the repository can't be swapped now.
    second = add_task(ravi, project, "Search")
    assert "already finishes" in finish(meera, project, second, sha, expect=409)["error"]
    meera.put(f"/teams/{project}/setup/repo", {"url": "github.com/team/other"}, expect=409)


def test_the_mentor_can_send_a_task_back(ready: Team) -> None:
    ravi, meera, project = ready
    task = ravi.get(f"/teams/{project}")["tasks"][0]["id"]
    path = f"/teams/{project}/tasks/{task}"
    ravi.put(path, {"title": "New", "week": 1}, expect=409)
    meera.post(f"{path}/send-back", {"note": "x"}, expect=403)
    space = ravi.post(f"{path}/send-back", {"note": "Pins overlap on phones."}, expect=200)
    assert space["tasks"][0]["stage"] == "doing"
    assert space["tasks"][0]["sent_back"] == "Pins overlap on phones."
    assert space["tasks"][0]["commit_sha"] == ""
    assert meera.heard("sent back")


def test_somebody_elses_commit_is_pointed_out(app: FastAPI, team: Team, checks: FakeChecks) -> None:
    ravi, meera, project = team
    with app.state.database.engine.begin() as connection:
        connection.exec_driver_sql(
            "UPDATE users SET github_login = 'meera-dev' WHERE name = 'Meera'"
        )
    meera.put(f"/teams/{project}/setup/repo", {"url": LINKS["repo"]})
    own = finish(meera, project, add_task(ravi, project), checks.push("aaaaaaa", "Meera-Dev"))
    assert own["tasks"][0]["commit_author"] == ""
    task = add_task(ravi, project, "Search")
    space = finish(meera, project, task, checks.push("bbbbbbb", "stranger"))
    assert [t["commit_author"] for t in space["tasks"] if t["id"] == task] == ["stranger"]


def test_leaving_puts_unfinished_tasks_back(team: Team) -> None:
    ravi, meera, project = team
    task = add_task(ravi, project)
    meera.post(f"/teams/{project}/tasks/{task}/pick-up", expect=200)
    meera.post(f"/teams/{project}/leave")
    left = ravi.get(f"/teams/{project}")["tasks"][0]
    assert left["assignee_id"] is None and left["stage"] == "todo"


# Daily activity


@pytest.fixture
def daily(app: FastAPI, settings: Settings) -> Iterator[TestClient]:
    settings.jobs_token = SecretStr("let me in")
    yield TestClient(app, headers={"Authorization": "Bearer let me in"})
    settings.jobs_token = SecretStr("")


def test_the_daily_job_is_locked(app: FastAPI, daily: TestClient, settings: Settings) -> None:
    assert TestClient(app).post("/api/jobs/daily").status_code == 404
    wrong = {"Authorization": "Bearer guess"}
    assert TestClient(app, headers=wrong).post("/api/jobs/daily").status_code == 404
    assert daily.post("/api/jobs/daily").json() == {"teams": 0, "quiet": 0, "failed": 0}
    settings.jobs_token = SecretStr("")
    empty = {"Authorization": "Bearer "}
    assert TestClient(app, headers=empty).post("/api/jobs/daily").status_code == 404


def test_mentors_hear_about_quiet_teams_once(
    team: Team, checks: FakeChecks, clock: FakeClock, daily: TestClient
) -> None:
    ravi, meera, project = team
    meera.put(f"/teams/{project}/setup/repo", {"url": LINKS["repo"]})

    def quiet_teams() -> int:
        count: int = daily.post("/api/jobs/daily").json()["quiet"]
        return count

    checks.push("aaaaaaa")
    assert quiet_teams() == 0
    assert ravi.get(f"/teams/{project}")["activity"]["days"][-1]["commits"] == 1
    clock.advance(days=3)
    assert quiet_teams() == 1
    assert "stuck" in ravi.get("/me/notifications")[0]["text"]
    assert ravi.get(f"/teams/{project}")["activity"]["is_quiet"]
    clock.advance(days=1)
    assert quiet_teams() == 0  # already told
    checks.push("bbbbbbb")
    clock.advance(minutes=10)
    assert quiet_teams() == 0
    clock.advance(days=3)
    assert quiet_teams() == 1  # a new quiet spell


def test_one_unreadable_team_does_not_stop_the_job(
    team: Team, checks: FakeChecks, daily: TestClient
) -> None:
    _, meera, project = team
    meera.put(f"/teams/{project}/setup/repo", {"url": LINKS["repo"]})
    checks.is_down = True
    assert daily.post("/api/jobs/daily").json() == {"teams": 1, "quiet": 0, "failed": 1}


# Review


def test_handing_in_too_early(team: Team, checks: FakeChecks) -> None:
    ravi, meera, project = team
    path = f"/teams/{project}"
    assert "setup" in meera.post(f"{path}/submit", expect=400)["error"]
    set_up(meera, project)
    assert "no tasks" in meera.post(f"{path}/submit", expect=400)["error"]
    task = add_task(ravi, project)
    assert "1 of 1" in meera.post(f"{path}/submit", expect=400)["error"]
    finish(meera, project, task, checks.push("abc1234"))
    checks.scan_result = Scan(900, "ERROR", 9, 2, 0, None)
    assert "quality gate" in meera.post(f"{path}/submit", expect=400)["error"]
    checks.scan_result = Scan(900, "OK", 0, 0, 0, None)
    checks.site_opens = False
    assert "live site" in meera.post(f"{path}/submit", expect=400)["error"]
    checks.site_opens = True
    checks.pipeline_result = "failure"
    assert "pipeline" in meera.post(f"{path}/submit", expect=400)["error"]


def test_a_project_is_reviewed_by_another_mentor(
    ready: Team, reviewer: Someone, client: TestClient
) -> None:
    ravi, meera, project = ready
    path = f"/teams/{project}"
    space = meera.post(f"{path}/submit", expect=200)
    assert space["project"]["status"] == "review"
    assert space["review"]["reviewer"]["name"] == "Farida"
    assert meera.post(f"{path}/submit", expect=409)
    meera.post(f"{path}/setup/live", expect=405)
    add = {"title": "Late", "week": 1}
    ravi.post(f"{path}/tasks", add, expect=409)  # nothing changes during a review

    assert reviewer.get("/me")["reviews_waiting"] == 1
    assert ravi.get("/reviews") == {"mine": [], "free": []}  # their own project
    ravi.get(f"/reviews/{project}", expect=404)
    meera.get(f"/reviews/{project}", expect=403)
    review = reviewer.get(f"/reviews/{project}")
    assert review["is_mine"] and not review["evidence"]["is_tiny"]
    assert review["team"][0]["tasks"] == 1

    decide = f"/reviews/{project}/decision"
    met = requirement_ids(review)
    good = {"is_approved": True, "met": met, "rank": "Solid", "feedback": "Clear and tested."}
    ravi.post(decide, good, expect=404)
    reviewer.post(decide, {**good, "met": met[:2]}, expect=400)
    reviewer.post(decide, {**good, "rank": None}, expect=422)
    reviewer.post(decide, {**good, "rank": "Amazing"}, expect=422)
    reviewer.post(decide, good)
    reviewer.post(decide, good, expect=404)

    [card] = client.get("/api/showcase").json()
    assert card["rank"] == "Solid"
    assert card["live_url"] == "https://map.onrender.com"
    assert card["mentor"]["name"] == "Ravi"
    assert [p["name"] for p in card["team"]] == ["Meera"]
    assert client.get("/api/showcase?rank=Outstanding").json() == []

    ravi.put(f"{path}/credit", {"credit": "Mentored"}, expect=403)
    meera.put(f"{path}/credit", {"credit": "Built the map in React."})
    mine = member(meera.get(path), "Meera")["id"]
    meera.post(f"{path}/members/{mine}/confirm", expect=400)  # not your own
    assert meera.get(f"/people/{meera.id}")["work"] == []
    ravi.post(f"{path}/members/{mine}/confirm", expect=200)
    profile = meera.get(f"/people/{meera.id}")
    assert profile["record"] == {"finished": 1, "left_midway": 0}
    assert profile["work"][0]["rank"] == "Solid"
    assert ravi.get(f"/people/{ravi.id}")["mentored"] == 1

    # Changing the words needs a new confirmation.
    meera.put(f"{path}/credit", {"credit": "Built everything."})
    assert meera.get(f"/people/{meera.id}")["work"] == []


def test_a_hello_world_page_goes_back(
    ready: Team, reviewer: Someone, checks: FakeChecks, clock: FakeClock, client: TestClient
) -> None:
    _, meera, project = ready
    checks.scan_result = Scan(12, "OK", 0, 0, 0, None)  # SonarQube is perfectly happy
    clock.advance(days=8)
    meera.post(f"/teams/{project}/submit", expect=200)
    review = reviewer.get(f"/reviews/{project}")
    assert review["evidence"]["is_tiny"]
    clock.advance(days=21)
    back = {"is_approved": False, "met": [], "feedback": "This is one page with a title."}
    reviewer.post(f"/reviews/{project}/decision", back)
    assert client.get("/api/showcase").json() == []

    space = meera.get(f"/teams/{project}")
    assert space["project"]["status"] == "open"
    assert space["review"]["feedback"] == "This is one page with a title."
    assert not member(space, "Meera")["is_quiet"]  # nobody could send updates meanwhile

    # The same mentor looks again, and sees what they said.
    meera.post(f"/teams/{project}/submit", expect=200)
    assert reviewer.get(f"/reviews/{project}")["earlier_feedback"] == back["feedback"]


def test_a_review_nobody_does_can_be_taken_over(
    ready: Team, reviewer: Someone, make: Make, clock: FakeClock
) -> None:
    _, meera, project = ready
    meera.post(f"/teams/{project}/submit", expect=200)
    asha = make("Asha")
    set_mentor(asha.app, asha.id)
    assert asha.get("/reviews")["free"] == []
    asha.post(f"/reviews/{project}/take", expect=409)
    clock.advance(days=5)
    assert len(asha.get("/reviews")["free"]) == 1
    asha.post(f"/reviews/{project}/take")
    assert reviewer.get("/reviews")["mine"] == []
    assert asha.get("/reviews")["mine"][0]["title"] == "Street food map"


def test_without_another_mentor_the_project_waits(ready: Team, make: Make) -> None:
    _, meera, project = ready
    space = meera.post(f"/teams/{project}/submit", expect=200)
    assert space["review"]["reviewer"] is None
    late = make("Asha")
    set_mentor(late.app, late.id)
    late.post(f"/reviews/{project}/take")
    assert late.get("/reviews")["mine"]
