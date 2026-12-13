from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fixora.api.schemas import ProviderBookingResponse
from fixora.auth.dependencies import require_roles
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.booking_response_service import respond_to_booking
from fixora.services.booking_status_service import get_booking_status
from fixora.services.dispatch_service import expire_stale_offers, select_provider_offer
from fixora.services.provider_booking_service import get_provider_bookings
from fixora.realtime import emit_booking_update

router = APIRouter(prefix="/bookings", tags=["Bookings"])

def _extract_start_code(booking: Booking, task: Task | None = None) -> str | None:
    """OTP kahi bhi stored ho, waha se nikaalo."""
    # 1. Booking model me direct field ho to
    for attr in ("start_code", "startCode", "start_otp", "otp", "start_work_code"):
        val = getattr(booking, attr, None)
        if isinstance(val, str) and len(val) == 4 and val.isdigit():
            return val
    # 1.5 FIX: work_start ke andar nested code ho to - assistant.py me ab yahi save hota hai
    sr = (task.special_requirements or {}) if task is not None else {}
    ws = sr.get("work_start")
    if isinstance(ws, dict):
        val = ws.get("code")
        if isinstance(val, str) and len(val) == 4 and val.isdigit():
            return val
    # 2. Task ke special_requirements me ho to (assistant flow me yahi banta hai)
    if task is not None:
        sr = task.special_requirements or {}
        for key in ("start_work_code", "start_code", "start_otp", "otp"):
            val = sr.get(key)
            if isinstance(val, str) and len(val) == 4 and val.isdigit():
                return val
    # 3. Booking explanation me ho to
    expl = booking.explanation or {}
    for key in ("start_work_code", "start_code", "start_otp", "otp"):
        val = expl.get(key)
        if isinstance(val, str) and len(val) == 4 and val.isdigit():
            return val
    return None

class CustomerBookingResponse(BaseModel):
    booking_id: UUID
    task_id: UUID
    status: str
    scheduled_start: datetime
    scheduled_end: datetime
    category_name: str
    task_description: str
    pickup_locality: str
    pickup_lat: float
    pickup_lng: float
    cost_tracking: dict
    provider_id: UUID
    provider_name: str
    provider_rating: float | None
    distance_km: float | None
    match_score: float
    # FIX: OTP customer ko bhejna hai, warna LiveTracking me •••• dikhega
    start_code: str | None = None
    startCode: str | None = None
    otp: str | None = None

@router.get("/customer/my", response_model=list[CustomerBookingResponse])
def my_customer_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """List customer bookings needed by the live tracking screen."""
    expire_stale_offers(db)
    statement = (
        select(Booking, Task, ServiceCategory, User, Provider)
        .join(Task, Task.id == Booking.task_id)
        .join(ServiceCategory, ServiceCategory.id == Task.category_id)
        # FIX: outerjoin - provider profile missing ho to bhi booking dikhe
        .outerjoin(User, User.id == Booking.provider_id)
        .outerjoin(Provider, Provider.user_id == Booking.provider_id)
        .where(
            Task.customer_id == current_user.id,
            # FIX: version filter hataya - warna bookings gayab ho jaati thi
            Booking.status.in_(
                (
                    "waiting_customer_choice",
                    "proposed",
                    "accepted",
                    "on_the_way",
                    "arrived",
                    "in_progress",
                    "completed",
                )
            ),
        )
        .order_by(Booking.scheduled_start.desc())
    )
    rows = db.execute(statement).all()
    result = []
    for booking, task, category, provider_user, provider_profile in rows:
        rating = None
        if provider_profile and provider_profile.rating_count:
            rating = round(provider_profile.rating_sum / provider_profile.rating_count, 1)
        completed_jobs = db.scalar(
            select(func.count(Booking.id)).where(
                Booking.provider_id == booking.provider_id,
                Booking.status == "completed",
            )
        ) or 0
        # FIX: OTP sirf accepted ke baad wali bookings me bhejo
        otp = _extract_start_code(booking, task) if booking.status in ("accepted", "on_the_way", "arrived", "in_progress", "completed") else None
        result.append(
            CustomerBookingResponse(
                booking_id=booking.id,
                task_id=task.id,
                status=booking.status,
                scheduled_start=booking.scheduled_start,
                scheduled_end=booking.scheduled_end,
                category_name=category.name,
                task_description=(
                    "Private sealed document delivery"
                    if category.name.casefold() == "document delivery"
                    else task.raw_text
                ),
                pickup_locality=task.pickup_locality,
                pickup_lat=task.pickup_lat,
                pickup_lng=task.pickup_lng,
                cost_tracking=dict((task.special_requirements or {}).get("cost_tracking") or {}),
                provider_id=booking.provider_id,
                provider_name=provider_user.name if provider_user else "Provider",
                provider_rating=rating,
                provider_completed_jobs=completed_jobs,
                distance_km=(booking.explanation or {}).get("distance_km"),
                match_score=booking.match_score,
                start_code=otp,
                startCode=otp,
                otp=otp,
            )
        )
    return result

class ProviderSelectionResponse(BaseModel):
    booking_id: UUID
    provider_id: UUID
    status: str
    scheduled_start: datetime
    scheduled_end: datetime

@router.post(
    "/customer/{booking_id}/select-provider",
    response_model=ProviderSelectionResponse,
)
async def choose_provider(
    booking_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """Confirm one recommendation and send the provider a timed offer."""
    try:
        expire_stale_offers(db)
        booking = select_provider_offer(db, booking_id, current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    task = db.get(Task, booking.task_id)
    await emit_booking_update(
        "booking:status",
        {
            "booking_id": str(booking.id),
            "task_id": str(booking.task_id),
            "provider_id": str(booking.provider_id),
            "status": booking.status,
        },
        customer_id=current_user.id,
        provider_id=booking.provider_id,
    )
    return ProviderSelectionResponse(
        booking_id=booking.id,
        provider_id=booking.provider_id,
        status=booking.status,
        scheduled_start=booking.scheduled_start,
        scheduled_end=booking.scheduled_end,
    )

class BookingResponseRequest(BaseModel):
    decision: Literal["accepted", "declined"]

class BookingResponseSchema(BaseModel):
    booking_id: UUID
    status: str
    provider_id: UUID
    scheduled_start: datetime
    scheduled_end: datetime

@router.post(
    "/{booking_id}/respond",
    response_model=BookingResponseSchema,
)
async def booking_response(
    booking_id: UUID,
    request: BookingResponseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    """Allow providers to accept or decline their proposed bookings."""

    try:
        expire_stale_offers(db)
        booking = respond_to_booking(
            db=db,
            booking_id=booking_id,
            provider_id=current_user.id,
            decision=request.decision,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    task = db.get(Task, booking.task_id)
    await emit_booking_update(
        "booking:status",
        {
            "booking_id": str(booking.id),
            "task_id": str(booking.task_id),
            "provider_id": str(booking.provider_id),
            "status": booking.status,
        },
        customer_id=task.customer_id if task else None,
        provider_id=booking.provider_id,
    )
    return BookingResponseSchema(
        booking_id=booking.id,
        status=booking.status,
        provider_id=booking.provider_id,
        scheduled_start=booking.scheduled_start,
        scheduled_end=booking.scheduled_end,
    )

class BookingEventResponse(BaseModel):
    event_type: str
    actor_user_id: UUID | None
    occurred_at: datetime

class BookingStatusResponse(BaseModel):
    booking_id: UUID
    status: str
    provider_id: UUID
    scheduled_start: datetime
    scheduled_end: datetime
    events: list[BookingEventResponse]
    # FIX: customer ko OTP status API se bhi mile
    start_code: str | None = None

@router.get(
    "/{booking_id}/status",
    response_model=BookingStatusResponse,
)
def booking_status(
    booking_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.CUSTOMER,
            UserRole.PROVIDER,
            UserRole.ADMIN,
        )
    ),
):
    """Return booking status and its event history."""

    try:
        booking, events = get_booking_status(
            db=db,
            booking_id=booking_id,
            current_user_id=current_user.id,
            current_user_role=current_user.role,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    # FIX: OTP sirf customer ko - provider ko nahi, warna OTP ka matlab khatam
    otp = None
    if current_user.role == UserRole.CUSTOMER:
        task = db.get(Task, booking.task_id)
        otp = _extract_start_code(booking, task)

    return BookingStatusResponse(
        booking_id=booking.id,
        status=booking.status,
        provider_id=booking.provider_id,
        scheduled_start=booking.scheduled_start,
        scheduled_end=booking.scheduled_end,
        events=[
            BookingEventResponse(
                event_type=event.event_type,
                actor_user_id=event.actor_user_id,
                occurred_at=event.occurred_at,
            )
            for event in events
        ],
        start_code=otp,
    )

@router.get(
    "/my",
    response_model=list[ProviderBookingResponse],
)
def my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    """Return all bookings assigned to the logged-in provider."""

    expire_stale_offers(db)
    return get_provider_bookings(
        db=db,
        provider_id=current_user.id,
    )