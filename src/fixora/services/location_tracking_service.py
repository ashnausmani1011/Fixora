
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.booking_locations import BookingLocation
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.tasks import Task

TRACKABLE_STATUSES = {"accepted", "on_the_way"}


def record_provider_location(
    db: Session, booking_id: UUID, provider_id: UUID, latitude: float, longitude: float
) -> BookingLocation:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise LookupError("Booking not found.")
    if booking.provider_id != provider_id:
        raise PermissionError("This booking does not belong to you.")
    if booking.status not in TRACKABLE_STATUSES:
        raise ValueError("Location updates are allowed only for accepted active bookings.")
    location = BookingLocation(
        booking_id=booking_id,
        provider_id=provider_id,
        latitude=latitude,
        longitude=longitude,
    )
    db.add(location)
    db.commit()
    db.refresh(location)
    return location


def get_latest_booking_location(
    db: Session, booking_id: UUID, user_id: UUID, role: UserRole
) -> tuple[Booking, BookingLocation | None]:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise LookupError("Booking not found.")
    if role == UserRole.PROVIDER:
        authorized = booking.provider_id == user_id
    elif role == UserRole.ADMIN:
        authorized = True
    else:
        task = db.get(Task, booking.task_id)
        authorized = task is not None and task.customer_id == user_id
    if not authorized:
        raise PermissionError("You are not allowed to view this booking location.")
    if booking.status not in TRACKABLE_STATUSES:
        return booking, None
    location = db.scalar(
        select(BookingLocation)
        .where(BookingLocation.booking_id == booking_id)
        .order_by(BookingLocation.recorded_at.desc())
        .limit(1)
    )
    return booking, location
