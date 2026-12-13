
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.location_tracking_service import (
    get_latest_booking_location,
    record_provider_location,
)

router = APIRouter(prefix="/bookings", tags=["Live Tracking"])


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class LocationResponse(BaseModel):
    booking_id: UUID
    status: str
    latitude: float | None = None
    longitude: float | None = None
    recorded_at: datetime | None = None


@router.post("/{booking_id}/location", status_code=status.HTTP_201_CREATED)
def update_location(
    booking_id: UUID,
    request: LocationUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    try:
        item = record_provider_location(
            db, booking_id, current_user.id, request.latitude, request.longitude
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {
        "booking_id": str(item.booking_id),
        "latitude": item.latitude,
        "longitude": item.longitude,
        "recorded_at": item.recorded_at,
    }


@router.get("/{booking_id}/location", response_model=LocationResponse)
def latest_location(
    booking_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.CUSTOMER, UserRole.PROVIDER, UserRole.ADMIN)
    ),
):
    try:
        booking, item = get_latest_booking_location(
            db, booking_id, current_user.id, current_user.role
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    return LocationResponse(
        booking_id=booking.id,
        status=booking.status,
        latitude=item.latitude if item else None,
        longitude=item.longitude if item else None,
        recorded_at=item.recorded_at if item else None,
    )
