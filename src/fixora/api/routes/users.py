
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from fixora.api.schemas import UserResponse
from fixora.auth.dependencies import get_current_user
from fixora.database.session import get_db
from fixora.database.users import User

router = APIRouter(prefix="/users", tags=["Users"])


class UserUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    preferred_language: Literal["en", "hi"] | None = None


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    """Return the currently authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    request: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the authenticated user's profile."""

    if request.name is None and request.preferred_language is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided.",
        )

    if request.name is not None:
        cleaned_name = request.name.strip()

        if not cleaned_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Name cannot be empty.",
            )

        current_user.name = cleaned_name

    if request.preferred_language is not None:
        current_user.preferred_language = request.preferred_language

    db.commit()
    db.refresh(current_user)

    return current_user
