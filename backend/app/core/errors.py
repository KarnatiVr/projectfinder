"""Errors the app raises on purpose. `main.py` turns them into HTTP responses.

Services raise these instead of HTTPException, so business rules know nothing about HTTP.
Messages are shown to people as they are, so write them for people.
"""


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotAuthenticatedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class TooManyAttemptsError(AppError):
    status_code = 429
