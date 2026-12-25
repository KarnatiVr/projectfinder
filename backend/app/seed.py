"""Sample people and projects for trying things out on your own machine.

    python -m app.seed

Every sample person logs in with the password below. It refuses to run in production, and does
nothing when the samples are already there.
"""

from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.core.database import Database
from app.core.security import PasswordHasher
from app.models import (
    CheckIn,
    Commit,
    Membership,
    Message,
    Project,
    ProjectRole,
    Requirement,
    SetupStep,
    Task,
    User,
    UserSkill,
)
from app.repositories.unit_of_work import UnitOfWork

PASSWORD = "sample-password"

MENTORS = ("Ravi", "Farida")
PEOPLE = {
    # name: status, level, hours, days, skills
    "Meera": ("Recent graduate", "Beginner", 8, [1, 3, 5], ["React", "JavaScript"]),
    "Ravi": ("Working in IT", "Expert", 6, [1, 3, 5, 6], ["Python", "FastAPI"]),
    "Farida": ("Moving into IT", "Intermediate", 10, [0, 2, 5], ["Figma", "Product planning"]),
    "Arjun": ("Student", "Beginner", 12, [4, 5, 6], ["Java", "SQL"]),
}

PROJECTS = [
    # mentor, title, summary, topic, level, roles, requirements
    (
        "Ravi",
        "Bus times for small towns",
        "Timetables for towns where no app has them. People search by stop, and it works without "
        "a network.",
        "Transport",
        "Beginner",
        [("Frontend", ["React"]), ("Testing", ["Test automation"])],
        [
            "Shows every bus from one town with its times",
            "Search by the name of a stop",
            "Still opens when the phone is offline",
        ],
    ),
    (
        "Farida",
        "Shared notes for study groups",
        "One page per topic that a group edits together before an exam.",
        "Education",
        "Beginner",
        [("Full stack", ["React", "Node.js"]), ("Backend", ["Java", "Spring Boot"])],
        [
            "A group can create a page and edit it together",
            "Old versions of a page can be brought back",
            "Only the group can see its pages",
        ],
    ),
    (
        "Farida",
        "Leaf disease checker",
        "Take a photo of a leaf and get the likely disease in Telugu.",
        "Farming",
        "Intermediate",
        [("AI / ML", ["Deep learning", "Python"]), ("Mobile", ["Flutter"])],
        [
            "Recognises diseases for three crops",
            "Shows how sure it is, and says when it doesn’t know",
            "All text is in Telugu and English",
        ],
    ),
]


def seed(uow: UnitOfWork, hasher: PasswordHasher) -> bool:
    if uow.users.by_email("ravi@example.com"):
        return False
    now = datetime.now(UTC)
    start = now - timedelta(days=9)
    password_hash = hasher.hash(PASSWORD)
    people: dict[str, User] = {}
    for name, (status, level, hours, days, skills) in PEOPLE.items():
        user = uow.users.create(
            email=f"{name.lower()}@example.com",
            password_hash=password_hash,
            name=f"{name} Sample",
        )
        assert user is not None
        user.mobile, user.status, user.city = "9000000000", status, "Nellore"
        user.starting_level, user.hours_per_week, user.days = level, hours, days
        user.languages, user.interests = ["Telugu", "English"], ["Education", "Transport"]
        user.onboarded_at = user.accountable_at = start
        user.is_mentor = name in MENTORS
        user.skills = [UserSkill(name=s, proof_url="https://github.com/") for s in skills]
        people[name] = user

    for mentor, title, summary, topic, level, roles, requirements in PROJECTS:
        leading = ProjectRole(position=0, name="Mentor", skills=[])
        project = Project(
            owner=people[mentor],
            title=title,
            summary=summary,
            topic=topic,
            level=level,
            weeks=6,
            hours_per_week=6,
            days=[1, 3, 5],
            languages=["Telugu", "English"],
            status="open",
            created_at=start,
            roles=[
                leading,
                *(
                    ProjectRole(position=i, name=name, skills=skills)
                    for i, (name, skills) in enumerate(roles, start=1)
                ),
            ],
            requirements=[Requirement(position=i, text=t) for i, t in enumerate(requirements)],
        )
        uow.projects.add(project)
        project.memberships.append(Membership(user=people[mentor], role=leading, joined_at=start))

    uow.flush(otherwise="Some samples are already there.")
    bus = next(p for p in uow.projects.open() if p.title == PROJECTS[0][1])
    ravi, arjun = bus.members[0], people["Arjun"]
    ravi.check_ins.append(
        CheckIn(
            week=0,
            done="Wrote the requirements and the first tasks",
            next_up="Look at the first search",
            blocker="",
            created_at=start,
        )
    )
    bus.memberships.append(Membership(user=arjun, role=bus.roles[2], joined_at=start))
    # A made-up repository, so checks against GitHub fail for this one.
    repo = "https://github.com/karma-sphere-samples/bus-times"
    for key, url in (("repo", repo), ("local", ""), ("protect", "")):
        bus.steps.append(SetupStep(key=key, url=url, done_by=arjun, done_at=start))
    for days_ago, count in ((8, 1), (6, 3), (5, 2), (2, 4), (1, 1)):
        uow.projects.add_commits(
            [
                Commit(
                    project_id=bus.id,
                    sha=f"{days_ago:02d}{n:02d}".ljust(40, "a"),
                    author="arjun-sample",
                    message="Sample work",
                    committed_at=now - timedelta(days=days_ago),
                )
                for n in range(count)
            ]
        )
    arjun.github_login = "arjun-sample"
    for title, details, week, stage in (
        ("Collect one town’s timetable", "A file with every bus, stop and time.", 1, "done"),
        ("Search by stop name", "Typing two letters shows matching stops.", 2, "todo"),
        ("Test the search", "Cover spelling mistakes and empty results.", 2, "doing"),
        ("Make it work offline", "Opens in flight mode after the first visit.", 3, "todo"),
    ):
        is_free = stage == "todo"
        uow.workspace.add(
            Task(
                project_id=bus.id,
                title=title,
                details=details,
                week=week,
                stage=stage,
                assignee_id=None if is_free else arjun.id,
                commit_sha="0800".ljust(40, "a") if stage == "done" else "",
                commit_author="arjun-sample" if stage == "done" else "",
                created_at=now,
            )
        )
    uow.workspace.add(
        Message(project_id=bus.id, user_id=ravi.user_id, text="Welcome!", created_at=now)
    )
    uow.commit()
    return True


def main() -> None:
    settings = get_settings()
    if settings.is_production:
        raise SystemExit("Samples are for your own machine, not for production.")
    database = Database(settings.database_url.get_secret_value())
    with database.session() as session:
        is_new = seed(UnitOfWork(session), PasswordHasher())
    database.close()
    names = ", ".join(f"{name.lower()}@example.com" for name in PEOPLE)
    print(
        f"Log in as {names} with {PASSWORD}. {' and '.join(MENTORS)} are mentors."
        if is_new
        else "The samples are already there."
    )


if __name__ == "__main__":
    main()
