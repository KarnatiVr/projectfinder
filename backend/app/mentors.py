"""Make somebody a mentor from the command line, for your own machine.

    python -m app.mentors asha@example.com
    python -m app.mentors asha@example.com --remove

Online, an admin does this from the person's profile. See ADMIN_GITHUB_LOGINS in the README.
"""

import argparse

from app.core.config import get_settings
from app.core.database import Database
from app.repositories.unit_of_work import UnitOfWork


def main() -> None:
    parser = argparse.ArgumentParser(description="Choose who is a mentor")
    parser.add_argument("email")
    parser.add_argument("--remove", action="store_true")
    wanted = parser.parse_args()
    database = Database(get_settings().database_url.get_secret_value())
    with UnitOfWork(database.session()) as uow:
        user = uow.users.by_email(wanted.email.lower())
        if user is None:
            raise SystemExit("Nobody signed up with that email.")
        user.is_mentor = not wanted.remove
        uow.commit()
        print(f"{user.name} is {'no longer' if wanted.remove else 'now'} a mentor.")
    database.close()


if __name__ == "__main__":
    main()
