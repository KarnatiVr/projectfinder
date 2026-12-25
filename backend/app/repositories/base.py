from sqlalchemy.orm import Session


class Repository:
    """The only layer that writes queries. Repositories never commit: see UnitOfWork."""

    def __init__(self, session: Session) -> None:
        self._session = session
