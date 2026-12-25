"""Password hashing and random tokens."""

import hashlib
import secrets

from argon2 import PasswordHasher as Argon2
from argon2.exceptions import InvalidHashError, VerificationError


class PasswordHasher:
    def __init__(self) -> None:
        self._argon2 = Argon2()
        self._decoy = self._argon2.hash(secrets.token_hex(16))

    def hash(self, password: str) -> str:
        return self._argon2.hash(password)

    def verify(self, password: str, hashed: str | None) -> bool:
        """Check a password. With no hash, spend the same time anyway,
        so response times don't reveal which emails have accounts."""
        try:
            return self._argon2.verify(hashed or self._decoy, password) and hashed is not None
        except (VerificationError, InvalidHashError):
            return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Only this hash is stored, so a leaked database can't be used to log in."""
    return hashlib.sha256(token.encode()).hexdigest()
