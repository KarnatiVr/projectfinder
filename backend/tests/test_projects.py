from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from tests.conftest import PROJECT, RIGHT_ANSWERS, Make


def ids(cards: list[dict[str, str]]) -> list[str]:
    return [card["title"] for card in cards]


def test_the_feed_is_different_for_different_people(make: Make) -> None:
    ravi = make("Ravi")
    ravi.starts(title="React work")
    ravi.starts(title="Python work", roles=[{"name": "Backend", "skills": ["Python"]}])
    react = make("Meera").get("/me/feed")
    python = make("Arjun", skills=[{"name": "Python", "proof_url": "a.com/b"}]).get("/me/feed")
    assert react["top"]["title"] == "React work"
    assert python["top"]["title"] == "Python work"


def test_every_project_appears_once_in_its_best_place(make: Make) -> None:
    ravi = make("Ravi")
    ravi.starts(title="Strong")
    ravi.starts(title="Food but too long", hours_per_week=20)
    make("Asha").starts(title="One change", topic="Health", hours_per_week=20)
    feed = make("Meera").get("/me/feed")
    assert feed["top"]["title"] == "Strong"
    assert ids(feed["interests"]) == ["Food but too long"]
    assert ids(feed["one_change"]) == ["One change"]
    assert feed["strong"] == []


def test_my_own_and_full_projects_stay_out_of_the_feed(make: Make) -> None:
    ravi, meera, arjun = make("Ravi"), make("Meera"), make("Arjun")
    project = ravi.starts()
    assert ravi.get("/me/feed")["top"] is None
    meera.asks(project)
    assert meera.get("/me/feed")["top"] is None  # waiting for an answer
    ravi.accepts_first()
    assert arjun.get("/me/feed")["top"] is None
    assert arjun.get("/projects") == []


def test_saving_and_hiding(make: Make) -> None:
    project = make("Ravi").starts()
    meera, path = make("Meera"), f"/projects/{project['id']}/mark"
    meera.put(f"{path}/saved", expect=204)
    assert meera.get("/me/saved")[0]["is_saved"]
    meera.put(f"{path}/hidden", expect=204)
    assert meera.get("/me/saved") == []
    feed = meera.get("/me/feed")
    assert feed["top"] is None and feed["hidden"] == 1
    assert len(meera.get("/projects")) == 1  # hiding is for the feed, search finds everything
    meera.delete("/me/hidden")
    assert meera.get("/me/feed")["top"]


def test_search(make: Make, client: TestClient) -> None:
    ravi = make("Ravi")
    ravi.starts(title="Bus times", topic="Transport", level="Intermediate")
    ravi.starts(title="Menu reader", roles=[{"name": "Data", "skills": ["Deep learning"]}])

    def found(query: str) -> list[str]:
        return sorted(ids(client.get(f"/api/projects?{query}").json()))

    assert found("") == ["Bus times", "Menu reader"]
    assert found("text=bus") == ["Bus times"]
    assert found("text=deep+learning") == ["Menu reader"]
    assert found("text=%25") == ["Bus times", "Menu reader"]  # % is not a wildcard
    assert found("role=Data") == ["Menu reader"]
    assert found("topic=Transport") == ["Bus times"]
    assert found("level=Beginner") == ["Menu reader"]
    assert found("language=Tamil") == []
    assert found("max_hours=5") == []


def test_visitors_see_projects_without_a_fit(make: Make, client: TestClient) -> None:
    project = make("Ravi").starts()
    detail = client.get(f"/api/projects/{project['id']}").json()
    assert detail["my_place"] == "visitor" and detail["fit"] is None
    assert client.post("/api/projects", json={}).status_code == 401


def test_joining(make: Make) -> None:
    ravi, meera = make("Ravi"), make("Meera")
    project = ravi.starts()
    meera.asks(project)
    meera.asks(project, expect=409)
    assert meera.get(f"/projects/{project['id']}")["my_place"] == "pending"
    assert ravi.get("/me")["requests_waiting"] == 1
    [request] = ravi.get("/requests")["received"]
    assert request["applicant"]["name"] == "Meera"
    assert request["fit"]["score"] == 100
    ravi.post(f"/requests/{request['id']}/accept")
    ravi.post(f"/requests/{request['id']}/accept", expect=409)
    assert meera.get(f"/projects/{project['id']}")["my_place"] == "member"
    assert "one-week trial" in meera.get("/me/notifications")[0]["text"]
    assert meera.get("/me")["unread"] == 1
    meera.post("/me/notifications/read")
    assert meera.get("/me")["unread"] == 0


def test_filling_a_role_answers_everyone_who_asked_for_it(make: Make) -> None:
    ravi, meera, arjun = make("Ravi"), make("Meera"), make("Arjun")
    project = ravi.starts()
    meera.asks(project)
    arjun.asks(project)
    ravi.accepts_first()
    assert ravi.get("/requests")["received"] == []
    answers = {person.get("/requests")["sent"][0]["status"] for person in (meera, arjun)}
    assert answers == {"accepted", "declined"}
    make("Late").asks(project, expect=409)


def test_only_the_owner_answers_and_only_the_sender_withdraws(make: Make) -> None:
    ravi, meera, arjun = make("Ravi"), make("Meera"), make("Arjun")
    meera.asks(ravi.starts())
    request = ravi.get("/requests")["received"][0]["id"]
    for path in ("accept", "decline"):
        meera.post(f"/requests/{request}/{path}", expect=404)
    arjun.post(f"/requests/{request}/withdraw", expect=404)
    meera.post(f"/requests/{request}/withdraw")
    ravi.post(f"/requests/{request}/accept", expect=409)


def test_nobody_takes_on_more_than_three_projects(make: Make) -> None:
    meera = make("Meera")
    mentors = [make(name) for name in ("Ravi", "Asha", "Farida", "Arjun")]
    for mentor in mentors[:3]:
        meera.asks(mentor.starts())
        mentor.accepts_first()
    assert "3 active projects" in meera.get("/me")["join_problem"]
    meera.asks(mentors[3].starts(), expect=403)


def test_a_mentor_leads_at_most_two_teams(make: Make) -> None:
    ravi = make("Ravi")
    ravi.starts()
    first = ravi.starts()
    ravi.post("/projects", PROJECT, expect=403)
    ravi.post(f"/projects/{first['id']}/close")
    ravi.starts()


def test_only_mentors_start_projects(make: Make) -> None:
    meera = make("Meera")
    meera.post("/me/accountability-check", {"answers": RIGHT_ANSWERS}, expect=200)
    assert "Only mentors" in meera.post("/projects", PROJECT, expect=403)["error"]


def test_a_project_needs_real_requirements(make: Make) -> None:
    ravi = make("Ravi")
    project = ravi.starts()
    assert [r["text"] for r in project["requirements"]] == PROJECT["requirements"]
    assert project["roles"][0]["name"] == "Mentor"
    response = ravi.post("/projects", {**PROJECT, "requirements": ["Works"]}, expect=422)
    assert "at least 3 requirements" in response["error"]


def test_closing_tells_people_who_were_waiting(make: Make) -> None:
    ravi, meera = make("Ravi"), make("Meera")
    project = ravi.starts()
    meera.asks(project)
    meera.post(f"/projects/{project['id']}/close", expect=404)
    ravi.post(f"/projects/{project['id']}/close")
    assert "no longer looking" in meera.get("/me/notifications")[0]["text"]
    meera.get(f"/projects/{project['id']}", expect=404)


def test_blocking_hides_people_from_each_other(make: Make) -> None:
    ravi, meera = make("Ravi"), make("Meera")
    project = ravi.starts()
    meera.asks(project)
    ravi.put(f"/people/{meera.id}/block", expect=204)
    assert ravi.get("/requests")["received"] == []
    assert meera.get("/me/feed")["top"] is None
    meera.get(f"/projects/{project['id']}", expect=404)
    meera.get(f"/people/{ravi.id}", expect=404)
    ravi.get(f"/people/{meera.id}", expect=404)
    assert ravi.get("/me/blocked") == [{"id": meera.id, "name": "Meera"}]
    assert meera.get("/me/blocked") == []  # they aren't told
    ravi.delete(f"/people/{meera.id}/block")
    meera.get(f"/projects/{project['id']}")


def test_reporting_also_blocks(make: Make) -> None:
    ravi, meera = make("Ravi"), make("Meera")
    meera.post(f"/people/{ravi.id}/report", {"reason": "Asked for money"})
    ravi.post(f"/people/{ravi.id}/report", {"reason": "Something else"}, expect=400)
    assert meera.get("/me/blocked")[0]["name"] == "Ravi"


def test_two_answers_at_the_same_moment_fill_a_role_once(make: Make) -> None:
    ravi, meera, arjun = make("Ravi"), make("Meera"), make("Arjun")
    project = ravi.starts()
    meera.asks(project)
    arjun.asks(project)
    paths = [f"/api/requests/{r['id']}/accept" for r in ravi.get("/requests")["received"]]
    cookies = dict(ravi.http.cookies)

    def accept(path: str) -> int:
        with TestClient(ravi.http.app, cookies=cookies) as browser:
            return browser.post(path).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(accept, paths)) == [204, 409]
    assert len(ravi.get(f"/teams/{project['id']}")["members"]) == 2
