"""The setup every team does by itself. There is no template on purpose: doing it is the experience.

What to do in each step is explained in the frontend, `pages/team/setupGuide.ts`.
"""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass(frozen=True)
class Step:
    key: str
    name: str
    needs_link: bool = False
    can_skip: bool = False


REPO, PIPELINE, SCAN, LIVE = "repo", "pipeline", "scan", "live"

STEPS = (
    Step(REPO, "Create the GitHub repository", needs_link=True),
    Step("local", "Run it on everyone’s computer"),
    Step("protect", "Protect the main branch"),
    Step(PIPELINE, "Set up the pipeline"),
    Step(SCAN, "Scan the code with SonarQube", needs_link=True),
    Step("database", "Set up the database on Neon", can_skip=True),
    Step(LIVE, "Put it online", needs_link=True),
)
BY_KEY = {step.key: step for step in STEPS}

# We open the live link from our server, so only hosts that can't point back inside it are allowed.
LIVE_HOSTS = (".onrender.com", ".pages.dev", ".workers.dev")

_REPO = re.compile(r"^([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})$")
_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")


def repo_name(link: str) -> str:
    """`owner/name` from a GitHub link, or an empty string."""
    url = urlparse(link)
    if url.hostname not in ("github.com", "www.github.com"):
        return ""
    name = "/".join(url.path.strip("/").split("/")[:2]).removesuffix(".git")
    return name if _REPO.match(name) and not name.endswith(("/.", "/..")) else ""


def scan_key(link: str) -> str:
    """The project key from a SonarQube Cloud link, or an empty string."""
    url = urlparse(link)
    if url.hostname != "sonarcloud.io":
        return ""
    query = parse_qs(url.query)
    return (query.get("id") or query.get("project") or [""])[0][:400]


def live_address(link: str) -> str:
    """The link, always https, or an empty string when we can't check that host."""
    url = urlparse(link)
    host = url.hostname or ""
    if not host.endswith(LIVE_HOSTS) or url.port:
        return ""
    return f"https://{host}{url.path}"


def commit_id(text: str, repo: str) -> str:
    """A commit ID from an ID or a link to a commit in `repo`, or an empty string."""
    text = text.strip()
    if "/" in text:
        link = text if "://" in text else f"https://{text}"
        parts = urlparse(link).path.strip("/").split("/")
        if repo_name(link).lower() != repo.lower() or len(parts) < 4 or parts[2] != "commit":
            return ""
        text = parts[3]
    text = text.lower()
    return text if _COMMIT.match(text) else ""
