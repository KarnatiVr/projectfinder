from dataclasses import dataclass
from datetime import timedelta

from app.core.config import Settings
from app.core.errors import AppError, ConflictError, NotAuthenticatedError
from app.core.security import PasswordHasher, hash_token, new_token
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.services.clock import Clock
from app.services.rate_limiter import Limit, RateLimiter

SIGNUPS_PER_ADDRESS = Limit("signup", 60)
LOGINS_PER_ADDRESS = Limit("login-address", 200)
LOGINS_PER_ACCOUNT = Limit("login-account", 10)  # from one address
LOGINS_PER_ACCOUNT_ANYWHERE = Limit("login-anywhere", 50)  # addresses can be faked
RESETS_PER_ADDRESS = Limit("reset-address", 60)
RESETS_PER_ACCOUNT = Limit("reset-account", 3)


@dataclass(frozen=True)
class SignedIn:
    user: User
    token: str


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str


class AuthService:
    """Accounts, login sessions and password resets.

    The per-address limits are high on purpose: a whole class can share one college network.
    """

    def __init__(
        self,
        uow: UnitOfWork,
        settings: Settings,
        hasher: PasswordHasher,
        limiter: RateLimiter,
        clock: Clock,
    ) -> None:
        self._uow = uow
        self._settings = settings
        self._hasher = hasher
        self._limiter = limiter
        self._clock = clock

    def sign_up(
        self, *, name: str, email: str, mobile: str, password: str, address: str
    ) -> SignedIn:
        self._limiter.hit(SIGNUPS_PER_ADDRESS, address)
        user = self._uow.users.create(
            email=email, password_hash=self._hasher.hash(password), name=name
        )
        if user is None:
            raise ConflictError("That email already has an account. Log in instead.")
        user.mobile = mobile
        return self.sign_in(user)

    def log_in(self, *, email: str, password: str, address: str) -> SignedIn:
        account = f"{address}:{email}"
        self._limiter.hit(LOGINS_PER_ADDRESS, address)
        self._limiter.hit(LOGINS_PER_ACCOUNT, account)
        self._limiter.hit(LOGINS_PER_ACCOUNT_ANYWHERE, email)
        user = self._uow.users.by_email(email)
        valid = self._hasher.verify(password, user.password_hash if user else None)
        if user is None or not valid:
            raise NotAuthenticatedError("That email and password don’t match.")
        self._limiter.clear(LOGINS_PER_ACCOUNT, account)
        return self.sign_in(user)

    def log_out(self, token: str) -> None:
        self._uow.sessions.delete(hash_token(token))
        self._uow.commit()

    def current_user(self, token: str | None) -> User:
        session = token and self._uow.sessions.active(hash_token(token), self._clock.now())
        if not session:
            raise NotAuthenticatedError("Log in to continue.")
        return session.user

    def request_reset(self, *, email: str, address: str) -> Email | None:
        """Prepare a reset email, or None when there is no such account.
        The route answers the same way for both, so it can't be used to look people up."""
        if not self._settings.has_email:
            raise AppError("Password reset by email isn’t available yet.")
        self._limiter.hit(RESETS_PER_ADDRESS, address)
        self._limiter.hit(RESETS_PER_ACCOUNT, email)
        user = self._uow.users.by_email(email)
        if user is None:
            return None
        token, minutes = new_token(), self._settings.reset_token_minutes
        self._uow.resets.delete_all_for(user.id)
        self._uow.resets.add(
            hash_token(token), user.id, self._clock.now() + timedelta(minutes=minutes)
        )
        self._uow.commit()
        # After '#', so the token never reaches server logs.
        link = f"{self._settings.app_url}/reset-password#{token}"
        return Email(
            to=user.email,
            subject="Reset your password",
            body=f"Hi {user.name},\n\nChoose a new password here:\n{link}\n\n"
            f"The link works once, for {minutes} minutes. "
            "If you didn’t ask for this, ignore this email and nothing will change.",
        )

    def reset_password(self, *, token: str, password: str) -> SignedIn:
        user_id = self._uow.resets.take(hash_token(token), self._clock.now())
        user = self._uow.user(user_id) if user_id else None
        if user is None:
            raise AppError("That reset link has expired or was already used. Ask for a new one.")
        user.password_hash = self._hasher.hash(password)
        self._uow.sessions.delete_all_for(user.id)  # sign out anyone using the old password
        return self.sign_in(user)

    def sign_in(self, user: User) -> SignedIn:
        token, now = new_token(), self._clock.now()
        self._uow.sessions.delete_expired(now)
        self._uow.sessions.add(
            hash_token(token), user.id, now + timedelta(days=self._settings.session_days)
        )
        self._uow.commit()
        return SignedIn(user, token)
