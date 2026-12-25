from alembic import context

from app.core.config import get_settings
from app.core.database import Database
from app.models import Base


def run() -> None:
    # Tests pass their own URL. Otherwise it comes from .env.
    url = context.config.attributes.get("url") or get_settings().database_url.get_secret_value()
    database = Database(url)
    with database.engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    database.close()


run()
