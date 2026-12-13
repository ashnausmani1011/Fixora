
from argon2 import PasswordHasher
from argon2.exceptions import (
    HashingError,
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plain-text password securely using Argon2."""

    if not isinstance(password, str):
        raise ValueError("Password must be a string.")

    if not password:
        raise ValueError("Password cannot be empty.")

    try:
        return password_hasher.hash(password)
    except HashingError as exc:
        raise RuntimeError("Password hashing failed.") from exc


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a plain-text password against its Argon2 hash."""

    if not isinstance(plain_password, str) or not plain_password:
        return False

    if not isinstance(hashed_password, str) or not hashed_password:
        return False

    try:
        return password_hasher.verify(
            hashed_password,
            plain_password,
        )

    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError,
    ):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """Check whether a stored password hash needs updating."""

    if not isinstance(hashed_password, str) or not hashed_password:
        return False

    try:
        return password_hasher.check_needs_rehash(hashed_password)
    except (VerificationError, InvalidHashError):
        return False
