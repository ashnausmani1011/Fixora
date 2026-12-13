
from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from fixora.auth.tokens import decode_access_token
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.users import User


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def _unauthorized(detail: str = "Invalid or expired access token.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Authenticate the request using a JWT and return the current database user.

    The database remains the source of truth for the user's role.
    """

    try:
        payload = decode_access_token(token)
    except Exception:
        raise _unauthorized()

    if not isinstance(payload, dict):
        raise _unauthorized()

    subject = payload.get("sub")

    if not isinstance(subject, str) or not subject.strip():
        raise _unauthorized("Invalid access token payload.")

    try:
        user_id = UUID(subject)
    except (ValueError, TypeError, AttributeError):
        raise _unauthorized("Invalid access token payload.")

    user = db.get(User, user_id)

    if user is None:
        raise _unauthorized("User account not found.")

    # Do not trust the role stored inside the JWT.
    # Always use the latest role from the database.
    try:
        UserRole(user.role)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has an invalid role.",
        )

    return user


def require_roles(*allowed_roles: UserRole) -> Callable:
    """
    Create a FastAPI dependency that permits only specified roles.

    Examples:
        Depends(require_roles(UserRole.CUSTOMER))
        Depends(require_roles(UserRole.PROVIDER))
        Depends(require_roles(UserRole.ADMIN))
        Depends(require_roles(UserRole.CUSTOMER, UserRole.PROVIDER))
    """

    if not allowed_roles:
        raise ValueError("At least one allowed role must be specified.")

    normalized_roles = set()

    for role in allowed_roles:
        try:
            normalized_roles.add(UserRole(role))
        except (ValueError, TypeError):
            raise ValueError(f"Invalid allowed role: {role!r}")

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        try:
            current_role = UserRole(current_user.role)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has an invalid role.",
            )

        if current_role not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker
