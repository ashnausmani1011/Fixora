
from datetime import time
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.provider_availability import ProviderAvailability
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.provider_availability_service import (
    set_provider_availability,
)
from fixora.services.provider_service import get_or_create_provider_profile

router = APIRouter(
    prefix="/providers/me/availability",
    tags=["Provider Availability"],
)


class ProviderAvailabilityRequest(BaseModel):
    weekday: int = Field(ge=1, le=7)
    start_time: time
    end_time: time


class ProviderAvailabilityResponse(BaseModel):
    model_config = {"from_attributes": True}

    provider_id: UUID
    weekday: int
    start_time: time
    end_time: time


@router.get(
    "",
    response_model=list[ProviderAvailabilityResponse],
)
def get_my_availability(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    get_or_create_provider_profile(db, current_user.id)
    return db.scalars(
        select(ProviderAvailability)
        .where(ProviderAvailability.provider_id == current_user.id)
        .order_by(ProviderAvailability.weekday)
    ).all()


@router.put(
    "",
    response_model=ProviderAvailabilityResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_availability(
    request: ProviderAvailabilityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    try:
        get_or_create_provider_profile(db, current_user.id)
        return set_provider_availability(
            db=db,
            provider_id=current_user.id,
            weekday=request.weekday,
            start_time=request.start_time,
            end_time=request.end_time,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{weekday}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_my_availability(
    weekday: int = Path(ge=1, le=7),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    get_or_create_provider_profile(db, current_user.id)
    db.execute(
        delete(ProviderAvailability).where(
            ProviderAvailability.provider_id == current_user.id,
            ProviderAvailability.weekday == weekday,
        )
    )
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
