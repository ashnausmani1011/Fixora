
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fixora.api.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from fixora.auth.service import authenticate_user, register_user
from fixora.auth.tokens import create_access_token
from fixora.database.session import get_db


router = APIRouter(prefix="/auth", tags=["Authentication"])


def _get_role_value(user) -> str:
    """Support both Enum-based and string-based database roles."""

    role = user.role

    if hasattr(role, "value"):
        role = role.value

    if not isinstance(role, str) or not role.strip():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has an invalid role.",
        )

    return role.strip().lower()


def _authenticate_or_reject(
    db: Session,
    email: str,
    password: str,
):
    """Shared authentication logic for login endpoints."""

    user = authenticate_user(
        db=db,
        email=email,
        password=password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    """
    Register a Customer or Provider account.

    Admin registration is permitted only through the protected
    admin setup code handled by the authentication service.
    """

    try:
        user = register_user(
            db=db,
            name=request.name,
            email=request.email,
            password=request.password,
            role=request.role,
            preferred_language=request.preferred_language,
            admin_setup_code=request.admin_setup_code,
        )

        return user

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate using email and password."""

    user = _authenticate_or_reject(
        db=db,
        email=request.email,
        password=request.password,
    )

    access_token = create_access_token(
        user_id=user.id,
        role=_get_role_value(user),
    )

    return TokenResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/token",
    response_model=None,
)
def login_for_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    OAuth2-compatible login endpoint for Swagger UI.

    Swagger sends the email through the username field.
    """

    user = _authenticate_or_reject(
        db=db,
        email=form_data.username,
        password=form_data.password,
    )

    access_token = create_access_token(
        user_id=user.id,
        role=_get_role_value(user),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }
