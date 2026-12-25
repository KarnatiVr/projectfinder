import re

from fastapi.testclient import TestClient

from tests.conftest import ACCOUNT, FakeClock, Outbox


def reset_token(outbox: Outbox) -> str:
    match = re.search(r"/reset-password#(\S+)", outbox.sent[-1]["body"])
    assert match
    return match[1]


def test_signup_signs_the_person_in(newcomer: TestClient) -> None:
    me = newcomer.get("/api/me")
    assert me.json()["name"] == "Asha"
    assert "password_hash" not in me.json()


def test_session_cookie_is_hidden_from_scripts(client: TestClient) -> None:
    response = client.post("/api/auth/signup", json={"name": "Asha", **ACCOUNT})
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_email_can_only_be_used_once_whatever_its_case(newcomer: TestClient) -> None:
    body = {"name": "Other", **ACCOUNT, "email": "ASHA@Example.com"}
    assert newcomer.post("/api/auth/signup", json=body).status_code == 409


def test_signup_explains_what_is_wrong(client: TestClient) -> None:
    body = {"name": "Asha", **ACCOUNT, "password": "short"}
    response = client.post("/api/auth/signup", json=body)
    assert response.status_code == 422
    assert response.json() == {"error": "Use a password of 8 to 200 characters."}


def test_login_and_logout(newcomer: TestClient) -> None:
    assert newcomer.post("/api/auth/logout").status_code == 204
    assert newcomer.get("/api/me").status_code == 401
    assert newcomer.post("/api/auth/login", json=ACCOUNT).status_code == 200
    assert newcomer.get("/api/me").status_code == 200


def test_unknown_email_and_wrong_password_look_the_same(newcomer: TestClient) -> None:
    wrong = newcomer.post("/api/auth/login", json={**ACCOUNT, "password": "nope"})
    unknown = newcomer.post("/api/auth/login", json={**ACCOUNT, "email": "who@example.com"})
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert wrong.status_code == 401


def test_login_is_limited_then_opens_again(newcomer: TestClient, clock: FakeClock) -> None:
    for _ in range(10):
        newcomer.post("/api/auth/login", json={**ACCOUNT, "password": "nope"})
    assert newcomer.post("/api/auth/login", json=ACCOUNT).status_code == 429
    clock.advance(minutes=16)
    assert newcomer.post("/api/auth/login", json=ACCOUNT).status_code == 200


def test_guessing_from_many_addresses_is_limited(newcomer: TestClient) -> None:
    app = newcomer.app
    for number in range(50):
        with TestClient(app, client=(f"10.0.0.{number}", 1)) as guesser:
            guesser.post("/api/auth/login", json={**ACCOUNT, "password": "nope"})
    assert newcomer.post("/api/auth/login", json=ACCOUNT).status_code == 429


def test_sessions_expire(newcomer: TestClient, clock: FakeClock) -> None:
    clock.advance(days=31)
    assert newcomer.get("/api/me").status_code == 401


def test_password_reset(newcomer: TestClient, outbox: Outbox) -> None:
    old_session = newcomer.cookies["session"]
    response = newcomer.post("/api/auth/forgot-password", json={"email": ACCOUNT["email"]})
    assert response.status_code == 202
    body = {"token": reset_token(outbox), "password": "a new password"}
    assert newcomer.post("/api/auth/reset-password", json=body).status_code == 200
    assert newcomer.get("/api/me").status_code == 200

    # The link works once, and the old password and session are gone.
    assert newcomer.post("/api/auth/reset-password", json=body).status_code == 400
    assert newcomer.post("/api/auth/login", json=ACCOUNT).status_code == 401
    newcomer.cookies.clear()
    newcomer.cookies.set("session", old_session)
    assert newcomer.get("/api/me").status_code == 401


def test_reset_link_expires(newcomer: TestClient, outbox: Outbox, clock: FakeClock) -> None:
    newcomer.post("/api/auth/forgot-password", json={"email": ACCOUNT["email"]})
    clock.advance(minutes=31)
    body = {"token": reset_token(outbox), "password": "a new password"}
    assert newcomer.post("/api/auth/reset-password", json=body).status_code == 400


def test_forgot_password_does_not_reveal_accounts(client: TestClient, outbox: Outbox) -> None:
    response = client.post("/api/auth/forgot-password", json={"email": "who@example.com"})
    assert response.status_code == 202
    assert outbox.sent == []


def test_other_websites_cannot_make_changes(newcomer: TestClient) -> None:
    response = newcomer.post("/api/auth/logout", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert newcomer.get("/api/me").status_code == 200


def test_signup_needs_an_indian_mobile_number(client: TestClient) -> None:
    for wrong in ("", "12345", "1234567890", "+919000000000"):
        body = {"name": "Asha", **ACCOUNT, "mobile": wrong}
        response = client.post("/api/auth/signup", json=body)
        assert response.status_code == 422
        assert response.json() == {"error": "Enter a 10-digit Indian mobile number."}
