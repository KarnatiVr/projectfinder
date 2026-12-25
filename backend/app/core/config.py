"""Settings, read once from environment variables or `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: SecretStr
    environment: Literal["development", "production"] = "development"
    app_url: str = ""
    # Render sets this by itself, so APP_URL is only needed for your own domain.
    render_external_url: str = ""

    session_days: int = 30
    reset_token_minutes: int = 30

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = "Karma Sphere <hello@example.com>"

    # From github.com/settings/developers. Empty hides everything about GitHub.
    github_client_id: str = ""
    github_client_secret: SecretStr = SecretStr("")

    # GitHub names, separated by commas, of the people who can make others mentors.
    admin_github_logins: str = ""

    # Lets the daily GitHub Action start the daily job. Empty switches the job off.
    jobs_token: SecretStr = SecretStr("")

    # Where reports about people are sent. Empty keeps them in the database only.
    moderator_email: str = ""

    # Built frontend, served by the API when the folder exists.
    frontend_dir: Path = Path("../frontend/dist")

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: SecretStr) -> SecretStr:
        """Hosts hand out `postgres://` URLs. SQLAlchemy needs the driver named."""
        url = value.get_secret_value()
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return SecretStr("postgresql+psycopg://" + url.removeprefix(prefix))
        return value

    @field_validator("app_url")
    @classmethod
    def drop_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @model_validator(mode="after")
    def choose_address(self) -> Self:
        self.app_url = self.app_url or self.render_external_url or "http://localhost:5173"
        return self

    @model_validator(mode="after")
    def production_is_safe(self) -> Self:
        if self.is_production and not self.app_url.startswith("https://"):
            raise ValueError("APP_URL must start with https:// in production")
        return self

    @property
    def has_email(self) -> bool:
        """Without an email service, development prints emails and production can't send any."""
        return bool(self.smtp_host) or not self.is_production

    @property
    def has_github(self) -> bool:
        return bool(self.github_client_id and self.github_client_secret.get_secret_value())

    @property
    def admins(self) -> set[str]:
        return {
            name.strip().lower() for name in self.admin_github_logins.split(",") if name.strip()
        }

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
