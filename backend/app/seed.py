"""Sample people and projects for trying things out on your own machine.

    python -m app.seed

Every sample person logs in with the password below. It refuses to run in production, and does
nothing when the samples are already there.
"""

from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.core.database import Database
from app.core.security import PasswordHasher
from app.models import CheckIn, Membership, Message, Project, ProjectRole, Task, User, UserSkill
from app.repositories.unit_of_work import UnitOfWork

PASSWORD = "sample-password"

PEOPLE = {
    # name: status, level, hours, days, skills
    "Meera": ("Recent graduate", "Beginner", 8, [1, 3, 5], ["React", "JavaScript"]),
    "Ravi": ("Working in IT", "Expert", 6, [1, 3, 5, 6], ["Python", "FastAPI"]),
    "Farida": ("Moving into IT", "Intermediate", 10, [0, 2, 5], ["Figma", "Product planning"]),
    "Arjun": ("Student", "Beginner", 12, [4, 5, 6], ["Java", "SQL"]),
}

PROJECTS = [
    (
        "Ravi",
        "Bus times for small towns",
        "Timetables for towns where no app has them. Finished means one town, searchable, and "
        "usable without a network.",
        "Transport",
        "Beginner",
        [("Frontend", ["React"]), ("Testing", ["Test automation"])],
    ),
    (
        "Farida",
        "Shared notes for study groups",
        "One page per topic that a group edits together. Finished means ten people used it for "
        "an exam.",
        "Education",
        "Beginner",
        [("Full stack", ["React", "Node.js"]), ("Backend", ["Java", "Spring Boot"])],
    ),
    (
        "Farida",
        "Leaf disease checker",
        "Take a photo of a leaf and get the likely disease in Telugu. Finished means three crops.",
        "Farming",
        "Intermediate",
        [("AI / ML", ["Deep learning", "Python"]), ("Mobile", ["Flutter"])],
    ),
    (
        "Arjun",
        "Hostel mess menu bot",
        "Asks what you want to eat and tells the kitchen how much to cook. Finished means one "
        "hostel for a month.",
        "Food",
        "Beginner",
        [("Backend", ["Python"]), ("UI / UX design", ["Figma"])],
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
        user.skills = [UserSkill(name=s, proof_url="https://github.com/") for s in skills]
        people[name] = user

    for owner, title, summary, topic, level, roles in PROJECTS:
        mine = ProjectRole(position=0, name="Product", skills=["Product planning"])
        project = Project(
            owner=people[owner],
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
                mine,
                *(
                    ProjectRole(position=i, name=name, skills=skills)
                    for i, (name, skills) in enumerate(roles, start=1)
                ),
            ],
        )
        uow.projects.add(project)
        project.memberships.append(Membership(user=people[owner], role=mine, joined_at=start))

    uow.flush(otherwise="Some samples are already there.")
    bus = next(p for p in uow.projects.open() if p.title == PROJECTS[0][1])
    ravi = bus.members[0]
    ravi.check_ins.append(
        CheckIn(
            week=0,
            done="Got the first timetable",
            next_up="Search by stop",
            blocker="",
            created_at=start,
        )
    )
    for title, week, stage in (
        ("Collect one town’s timetable", 1, "done"),
        ("Search by stop name", 2, "doing"),
        ("Make it work offline", 3, "todo"),
    ):
        uow.workspace.add(
            Task(project_id=bus.id, title=title, week=week, stage=stage, created_at=now)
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
    print(f"Log in as {names} with {PASSWORD}" if is_new else "The samples are already there.")


if __name__ == "__main__":
    main()
