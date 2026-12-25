"""Field types shared by requests. Every string has a limit."""

from typing import Annotated, Any

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints

from app.domain import catalog


def _one_of(allowed: tuple[str, ...]) -> Any:
    def check(value: str) -> str:
        if value not in allowed:
            raise ValueError("not one of the choices")
        return value

    return AfterValidator(check)


def _unique(values: list[Any]) -> list[Any]:
    return list(dict.fromkeys(values))


def _web_link(value: Any) -> Any:
    """Accept `github.com/me`, and refuse anything that isn't a web address."""
    if not isinstance(value, str) or not value.strip():
        return ""
    link = value.strip()
    if "://" not in link:
        link = f"https://{link}"
    scheme, _, rest = link.partition("://")
    host = rest.split("/")[0]
    if scheme.lower() not in ("http", "https") or "." not in host or " " in link or "@" in host:
        raise ValueError("not a web address")
    return link


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Level = Annotated[str, _one_of(catalog.LEVELS)]
Status = Annotated[str, _one_of(catalog.STATUSES)]
RoleName = Annotated[str, _one_of(catalog.ROLES)]
Rank = Annotated[str, _one_of(catalog.RANKS)]
Topic = Annotated[str, _one_of(catalog.TOPICS)]
Language = Annotated[str, _one_of(catalog.LANGUAGES)]
Skill = Annotated[str, _one_of(catalog.SKILLS)]
Day = Annotated[int, Field(ge=0, le=6)]
Days = Annotated[list[Day], Field(min_length=1, max_length=7), AfterValidator(_unique)]
Languages = Annotated[list[Language], Field(min_length=1, max_length=8), AfterValidator(_unique)]
Hours = Annotated[int, Field(ge=1, le=40)]
WebLink = Annotated[str, BeforeValidator(_web_link), Field(max_length=300)]


def text(limit: int, *, required: bool = True) -> Any:
    return StringConstraints(
        strip_whitespace=True, min_length=1 if required else 0, max_length=limit
    )
