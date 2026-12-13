from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from fixora.api.schemas import ProviderCreateRequest, ProviderResponse
from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.provider_service import (
    create_provider_profile,
    get_or_create_provider_profile,
)

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("/me", response_model=ProviderResponse)
def get_my_provider_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    """Return the provider profile, creating safe defaults for older accounts."""
    return get_or_create_provider_profile(db, current_user.id)

@router.post(
    "/me",
    response_model=ProviderResponse,
)
def create_my_provider_profile(
    request: ProviderCreateRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    provider, created = create_provider_profile(db, current_user.id, request)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return provider