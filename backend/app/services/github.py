"""Signing in with GitHub, and finding proof of skills in somebody's public repositories.

We ask for the name, email and public repositories, use the access token once, and forget it.
"""

import logging
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from app.core.config import Settings
from app.core.errors import AppError, ConflictError
from app.domain.catalog import GITHUB_LANGUAGES
from app.models import User, UserSkill
from app.repositories.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)
SKILLS_FROM_GITHUB = 6


@dataclass(frozen=True)
class GitHubRepository:
    url: str
    language: str


@dataclass(frozen=True)
class GitHubAccount:
    id: int
    login: str
    name: str
    email: str  # confirmed by GitHub, or empty
    repositories: tuple[GitHubRepository, ...]  # their own work, newest first


class GitHubClient(Protocol):
    def sign_in_url(self, state: str) -> str: ...

    def account(self, code: str) -> GitHubAccount: ...


class HttpGitHubClient:
    def __init__(self, settings: Settings) -> None:
        self._id = settings.github_client_id
        self._secret = settings.github_client_secret
        self._callback = f"{settings.app_url}/api/auth/github/callback"

    def sign_in_url(self, state: str) -> str:
        query = {
            "client_id": self._id,
            "redirect_uri": self._callback,
            "scope": "read:user user:email",
            "state": state,
        }
        return f"https://github.com/login/oauth/authorize?{urlencode(query)}"

    def account(self, code: str) -> GitHubAccount:
        try:
            with httpx.Client(timeout=10) as http:
                return self._fetch(http, code)
        except (httpx.HTTPError, KeyError, ValueError) as error:
            logger.warning("GitHub sign-in failed: %s", type(error).__name__)
            raise AppError("GitHub didn’t answer as expected. Try again.") from error

    def _fetch(self, http: httpx.Client, code: str) -> GitHubAccount:
        answer = http.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": self._id,
                "client_secret": self._secret.get_secret_value(),
                "code": code,
                "redirect_uri": self._callback,
            },
        )
        answer.raise_for_status()
        headers = {
            "Authorization": f"Bearer {answer.json()['access_token']}",
            "Accept": "application/vnd.github+json",
        }

        def get(path: str, **params: str) -> Any:
            response = http.get(f"https://api.github.com{path}", headers=headers, params=params)
            response.raise_for_status()
            return response.json()

        person = get("/user")
        email = next(
            (e["email"] for e in get("/user/emails") if e["primary"] and e["verified"]), ""
        )
        repositories = get(
            "/user/repos", visibility="public", affiliation="owner", sort="pushed", per_page="100"
        )
        return GitHubAccount(
            id=person["id"],
            login=person["login"],
            name=(person.get("name") or person["login"])[:80],
            email=email.lower(),
            repositories=tuple(
                GitHubRepository(repo["html_url"], repo["language"] or "")
                for repo in repositories
                if not repo["fork"]
            ),
        )


class GitHubService:
    def __init__(self, uow: UnitOfWork, client: GitHubClient) -> None:
        self._uow = uow
        self._client = client

    def sign_in_url(self, state: str) -> str:
        return self._client.sign_in_url(state)

    def connect(self, code: str, user: User | None) -> User:
        """Connect GitHub to `user`, or find or create an account when nobody is signed in."""
        account = self._client.account(code)
        known = self._uow.users.by_github_id(account.id)
        if user is None:
            user = known or self._create(account)
        elif known and known.id != user.id:
            raise ConflictError("That GitHub account is already used by another profile.")
        user.github_id, user.github_login = account.id, account.login
        self._add_proof(user, account)
        self._uow.commit()
        return user

    def _create(self, account: GitHubAccount) -> User:
        if not account.email:
            raise AppError(
                "Your GitHub account has no confirmed email. Sign up with email instead."
            )
        user = self._uow.users.create(email=account.email, password_hash=None, name=account.name)
        if user is None:
            # Never join them up on our own: whoever made that account may not own the email.
            raise ConflictError(
                "Your GitHub email already has an account here. "
                "Log in with your password, then connect GitHub from your profile."
            )
        return user

    @staticmethod
    def _add_proof(user: User, account: GitHubAccount) -> None:
        found: dict[str, str] = {}
        for repository in account.repositories:
            skill = GITHUB_LANGUAGES.get(repository.language)
            if skill and skill not in found and len(found) < SKILLS_FROM_GITHUB:
                found[skill] = repository.url[:300]
        mine = {skill.name: skill for skill in user.skills}
        for name, url in found.items():
            if name not in mine:
                user.skills.append(UserSkill(name=name, proof_url=url))
            elif not mine[name].proof_url:
                mine[name].proof_url = url
