from urllib.parse import parse_qs, urlparse

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from tests.conftest import PROFILE, PROJECT, RIGHT_ANSWERS, Make, set_mentor


def github(client: TestClient, code: str) -> str:
    """Go to GitHub and back. Returns where the person lands."""
    away = client.get("/api/auth/github", follow_redirects=False)
    state = parse_qs(urlparse(away.headers["location"]).query)["state"][0]
    back = client.get(
        f"/api/auth/github/callback?code={code}&state={state}", follow_redirects=False
    )
    return back.headers["location"]


def test_new_people_finish_their_profile_first(newcomer: TestClient) -> None:
    me = newcomer.get("/api/me").json()
    assert not me["is_onboarded"]
    assert newcomer.get("/api/me/feed").status_code == 403


def test_profile_sets_the_level_once(newcomer: TestClient) -> None:
    experience = {**PROFILE["experience"], "has_finished_alone": True, "has_worked_in_team": True}
    body = {**PROFILE, "name": "Asha", "experience": experience}
    me = newcomer.put("/api/me", json=body).json()
    assert me["level"] == "Intermediate"
    assert me["can_join"]
    assert me["skills"] == [{"name": "React", "proof_url": "https://github.com/someone/project"}]
    again = newcomer.put("/api/me", json={**PROFILE, "name": "Asha"}).json()
    assert again["level"] == "Intermediate"


def test_proof_must_be_a_web_address(newcomer: TestClient) -> None:
    for link in ("javascript:alert(1)", "data://text/html.x", "my project", "https://a@evil.com"):
        body = {**PROFILE, "name": "Asha", "skills": [{"name": "React", "proof_url": link}]}
        assert newcomer.put("/api/me", json=body).status_code == 422, link


def test_unknown_choices_are_refused(newcomer: TestClient) -> None:
    body = {**PROFILE, "name": "Asha", "interests": ["Gossip"]}
    response = newcomer.put("/api/me", json=body)
    assert response.json() == {"error": "Pick at least one interest."}


def test_public_profile_keeps_contact_details_private(make: Make, client: TestClient) -> None:
    asha = make("Asha")
    profile = client.get(f"/api/people/{asha.id}")
    assert profile.status_code == 200
    assert "email" not in profile.json() and "mobile" not in profile.json()
    assert "9000000000" not in profile.text and "example.com" not in profile.text


def test_joining_needs_proof(make: Make) -> None:
    project = make("Ravi").starts()
    meera = make("Meera", skills=[{"name": "React", "proof_url": ""}])
    assert "proves" in meera.asks(project, expect=403)["error"]


def test_starting_a_project_needs_the_accountability_check(make: Make) -> None:
    ravi = make("Ravi")
    set_mentor(ravi.app, ravi.id)
    ravi.post("/projects", PROJECT, expect=403)
    assert all("answer" not in question for question in ravi.get("/me/accountability-check"))
    answers = {**RIGHT_ANSWERS, "busy": 0}
    result = ravi.post("/me/accountability-check", {"answers": answers}, expect=200)
    assert not result["passed"] and list(result["hints"]) == ["busy"]
    ravi.post("/projects", PROJECT, expect=403)
    ravi.starts()


def test_github_creates_an_account_with_proof(client: TestClient) -> None:
    assert github(client, "asha") == "/welcome"
    me = client.get("/api/me").json()
    assert me["github_login"] == "asha-codes"
    assert {skill["name"]: skill["proof_url"] for skill in me["skills"]} == {
        "Python": "https://github.com/asha-codes/bot",
        "TypeScript": "https://github.com/asha-codes/shop",
    }


def test_github_signs_in_the_same_person_again(app: FastAPI, client: TestClient) -> None:
    github(client, "asha")
    client.put("/api/me", json={**PROFILE, "name": "Asha"})
    other_browser = TestClient(app)
    assert github(other_browser, "asha") == "/feed"
    assert other_browser.get("/api/me").json()["id"] == client.get("/api/me").json()["id"]


def test_github_never_takes_over_an_account_with_the_same_email(
    app: FastAPI, newcomer: TestClient
) -> None:
    stranger = TestClient(app)
    assert github(stranger, "asha").startswith("/login?problem=")
    assert stranger.get("/api/me").status_code == 401
    # Signed in with the password, the same person can connect it.
    assert github(newcomer, "asha") == "/welcome"
    assert newcomer.get("/api/me").json()["github_login"] == "asha-codes"


def test_one_github_account_belongs_to_one_person(app: FastAPI, make: Make) -> None:
    github(TestClient(app), "asha")
    ravi = make("Ravi")
    assert github(ravi.http, "asha").startswith("/profile?problem=")
    assert ravi.get("/me")["github_login"] == ""


def test_github_without_a_confirmed_email(client: TestClient) -> None:
    assert github(client, "no-email").startswith("/login?problem=")


def test_github_answers_must_match_who_asked(client: TestClient) -> None:
    client.get("/api/auth/github", follow_redirects=False)
    back = client.get("/api/auth/github/callback?code=asha&state=forged", follow_redirects=False)
    assert back.headers["location"].startswith("/login?problem=")
    assert client.get("/api/me").status_code == 401


def test_health_and_catalog(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    assert "React" in client.get("/api/catalog").json()["skills"]


def test_admins_choose_mentors_and_github_vouches_for_admins(
    app: FastAPI, settings: Settings, make: Make
) -> None:
    settings.admin_github_logins = "someone, Asha-Codes"
    try:
        ravi, asha = make("Ravi"), make("Asha")
        # The right email or name isn't enough. Only the connected GitHub account counts.
        asha.put(f"/people/{ravi.id}/mentor", expect=403)
        assert github(asha.http, "asha") == "/profile"
        assert asha.get("/me")["is_admin"]
        asha.put(f"/people/{ravi.id}/mentor", expect=204)
        assert ravi.get("/me")["is_mentor"]
        assert "mentor now" in ravi.get("/me/notifications")[0]["text"]
        ravi.put(f"/people/{ravi.id}/mentor", expect=403)
        asha.delete(f"/people/{ravi.id}/mentor")
        assert not ravi.get(f"/people/{ravi.id}")["is_mentor"]
    finally:
        settings.admin_github_logins = ""


def test_joining_needs_github_once_it_is_set_up(settings: Settings, make: Make) -> None:
    project = make("Ravi").starts()
    meera = make("Meera")
    settings.github_client_id, settings.github_client_secret = "id", SecretStr("secret")
    try:
        assert "Connect GitHub" in meera.asks(project, expect=403)["error"]
        github(meera.http, "asha")
        meera.asks(project)
    finally:
        settings.github_client_id, settings.github_client_secret = "", SecretStr("")
