"""Database engine and sessions."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


class Database:
    """Owns the connection pool. One instance lives for the whole process."""

    def __init__(self, url: str) -> None:
        self.engine: Engine = create_engine(
            url,
            pool_pre_ping=True,  # hosted databases close idle connections
            # Server-side prepared statements break behind PgBouncer (Supabase, Neon poolers).
            connect_args={"prepare_threshold": None},
        )
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)

    def session(self) -> Session:
        return self._sessions()

    def close(self) -> None:
        self.engine.dispose()
