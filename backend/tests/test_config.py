"""What the live site needs before it starts."""

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.services.email import NoEmailSender, build_email_sender


def production(**values: str) -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url=SecretStr("postgres://x"),
        environment="production",
        **values,  # type: ignore[arg-type]
    )


def test_render_gives_the_address() -> None:
    assert production(render_external_url="https://a.onrender.com").app_url == (
        "https://a.onrender.com"
    )


def test_own_domain_wins() -> None:
    site = production(render_external_url="https://a.onrender.com", app_url="https://b.in/")
    assert site.app_url == "https://b.in"


def test_production_needs_https() -> None:
    with pytest.raises(ValidationError):
        production()


def test_reset_links_never_reach_the_logs(
    capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    site = production(app_url="https://b.in")
    sender = build_email_sender(site)
    assert isinstance(sender, NoEmailSender) and not site.has_email
    sender.send(to="a@b.in", subject="Reset", body="secret-link")
    assert "secret-link" not in capsys.readouterr().out + caplog.text
