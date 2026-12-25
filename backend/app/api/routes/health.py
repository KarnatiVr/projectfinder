from fastapi import APIRouter, Request
from sqlalchemy import text

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> dict[str, str]:
    """For the host's health checks: fails when the database can't be reached."""
    with request.app.state.database.engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
