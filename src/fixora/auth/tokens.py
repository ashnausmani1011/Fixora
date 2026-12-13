
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import jwt
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


if not SECRET_KEY or not SECRET_KEY.strip():
    raise RuntimeError(
        "JWT_SECRET_KEY is not configured in the environment."
    )


def create_access_token(user_id: UUID, role: str) -> str:
    """
    Create a signed JWT access token.

    The role claim is informational. Authorization must always
    verify the user's current role from the database.
    """

    if not isinstance(user_id, UUID):
        raise ValueError("user_id must be a valid UUID.")

    if not isinstance(role, str) or not role.strip():
        raise ValueError("A valid user role is required.")

    now = datetime.now(UTC)

    payload = {
        "sub": str(user_id),
        "role": role.strip().lower(),
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> dict | None:
    """
    Decode and validate a JWT access token.

    Returns:
        Decoded claims dictionary if valid.
        None if invalid, expired or malformed.
    """

    if not isinstance(token, str) or not token.strip():
        return None

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "iat", "exp"],
            },
        )

        subject = payload.get("sub")

        if not isinstance(subject, str):
            return None

        UUID(subject)

        role = payload.get("role")

        if not isinstance(role, str) or not role.strip():
            return None

        return payload

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        OverflowError,
    ):
        return None
