from typing import Any

from tests.conftest import FakeClock, Make, Someone

Team = tuple[Someone, Someone, str]
REPORT = {"done": "Set up the page", "next_up": "Add the map"}


def member(space: dict[str, Any], name: str) -> dict[str, Any]:
    return next(m for m in space["members"] if m["person"]["name"] == name)


def test_a_team_space_is_only_for_the_team(team: Team, make: Make) -> None:
    _, _, project = team
    outsider = make("Arjun")
    outsider.get(f"/teams/{project}", expect=404)
    outsider.post(f"/teams/{project}/messages", {"text": "hi"}, expect=404)
    assert outsider.get("/teams") == []


def test_working_together(team: Team) -> None:
    ravi, meera, project = team
    path = f"/teams/{project}"
    space = ravi.post(
        f"{path}/tasks", {"title": "Map", "week": 2, "assignee_id": meera.id}, expect=200
    )
    task = space["tasks"][0]["id"]
    meera.patch(f"{path}/tasks/{task}", {"stage": "doing"})
    ravi.post(f"{path}/tasks", {"title": "Too late", "week": 9}, expect=400)
    meera.post(f"{path}/messages", {"text": "Started!"}, expect=200)
    meera.post(f"{path}/links", {"label": "Code", "url": "github.com/us/map"}, expect=200)
    meera.post(f"{path}/links", {"label": "Again", "url": "github.com/us/map"}, expect=409)
    meera.post(f"{path}/links", {"label": "Bad", "url": "javascript:x"}, expect=422)

    space = ravi.get(path)
    assert space["tasks"][0]["stage"] == "doing"
    assert space["messages"][0]["person"]["name"] == "Meera"
    assert space["links"][0]["url"] == "https://github.com/us/map"
    assert space["shared_days"] == [1, 3, 5]
    assert ravi.delete(f"{path}/tasks/{task}", expect=200)["tasks"] == []


def test_leaving_during_the_trial_leaves_no_mark(team: Team) -> None:
    ravi, meera, project = team
    assert meera.get(f"/teams/{project}")["can_leave_freely"]
    meera.post(f"/teams/{project}/leave")
    assert meera.get(f"/people/{meera.id}")["record"]["left_midway"] == 0
    assert len(ravi.get(f"/projects/{project}")["open_roles"]) == 1


def test_leaving_after_the_trial_shows(team: Team, clock: FakeClock) -> None:
    ravi, meera, project = team
    clock.advance(days=8)
    ravi.post(f"/teams/{project}/leave", expect=400)
    meera.post(f"/teams/{project}/leave")
    assert meera.get(f"/people/{meera.id}")["record"]["left_midway"] == 1


def test_check_in_once_a_week(team: Team, clock: FakeClock) -> None:
    _, meera, project = team
    path = f"/teams/{project}/check-ins"
    assert meera.get("/teams")[0]["needs_check_in"]
    space = meera.post(path, REPORT, expect=200)
    assert not member(space, "Meera")["needs_check_in"]
    meera.post(path, REPORT, expect=409)
    clock.advance(days=7)
    assert member(meera.post(path, REPORT, expect=200), "Meera")["last_check_in"]["week"] == 1


def test_a_quiet_teammate_can_be_replaced(team: Team, clock: FakeClock, make: Make) -> None:
    ravi, meera, project = team
    clock.advance(days=8)
    space = ravi.post(f"/teams/{project}/check-ins", REPORT, expect=200)
    gone = member(space, "Meera")
    assert not gone["is_quiet"]
    path = f"/teams/{project}/members/{gone['id']}/reopen-role"
    ravi.post(path, expect=400)

    clock.advance(days=7)
    assert member(ravi.get(f"/teams/{project}"), "Meera")["is_quiet"]
    meera.post(path, expect=403)
    ravi.post(path, expect=200)
    assert "two missed weekly updates" in meera.get("/me/notifications")[0]["text"]
    assert meera.get(f"/people/{meera.id}")["record"]["left_midway"] == 1
    make("Arjun").asks(ravi.get(f"/projects/{project}"))


def test_nobody_is_blamed_for_leaving_a_quiet_owner(team: Team, clock: FakeClock) -> None:
    _, meera, project = team
    clock.advance(days=15)
    assert meera.get(f"/teams/{project}")["can_leave_freely"]
    meera.post(f"/teams/{project}/leave")
    assert meera.get(f"/people/{meera.id}")["record"]["left_midway"] == 0


def test_the_owner_can_end_a_trial(team: Team) -> None:
    ravi, meera, project = team
    trial = member(ravi.get(f"/teams/{project}"), "Meera")
    ravi.post(f"/teams/{project}/members/{trial['id']}/reopen-role", expect=200)
    assert meera.get(f"/people/{meera.id}")["record"]["left_midway"] == 0


def test_finishing_puts_confirmed_work_on_profiles(team: Team) -> None:
    ravi, meera, project = team
    meera.put(f"/teams/{project}/credit", {"credit": "Early"}, expect=409)
    ravi.post(f"/projects/{project}/finish")
    path = f"/teams/{project}"
    mine = member(meera.get(path), "Meera")["id"]
    ravi.post(f"{path}/members/{mine}/confirm", expect=400)  # nothing written yet
    meera.put(f"{path}/credit", {"credit": "Built the map in React."})
    meera.post(f"{path}/members/{mine}/confirm", expect=400)  # not your own
    assert meera.get(f"/people/{meera.id}")["work"] == []

    ravi.post(f"{path}/members/{mine}/confirm", expect=200)
    profile = meera.get(f"/people/{meera.id}")
    assert profile["record"] == {"finished": 1, "left_midway": 0}
    assert profile["work"][0]["credit"] == "Built the map in React."
    assert profile["work"][0]["confirmed_by"] == [{"id": ravi.id, "name": "Ravi"}]

    # Changing the words needs a new confirmation.
    meera.put(f"{path}/credit", {"credit": "Built everything."})
    assert meera.get(f"/people/{meera.id}")["work"] == []


def test_a_project_needs_a_team_to_finish(make: Make) -> None:
    ravi = make("Ravi")
    ravi.post(f"/projects/{ravi.starts()['id']}/finish", expect=400)


def test_a_closed_project_marks_nobody(team: Team, clock: FakeClock) -> None:
    ravi, meera, project = team
    clock.advance(days=20)
    ravi.post(f"/projects/{project}/close")
    assert meera.get("/teams") == []
    assert meera.get(f"/people/{meera.id}")["record"] == {"finished": 0, "left_midway": 0}
