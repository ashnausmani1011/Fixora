from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.tasks import Task


def get_booking_status(
    db: Session,
    booking_id: UUID,
    current_user_id: UUID,
    current_user_role: UserRole,
) -> tuple[Booking, list[BookingEvent]]:
    """Return booking status and event history to an authorized user."""

    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id)
    )

    if booking is None:
        raise LookupError("Booking not found.")

    if current_user_role == UserRole.PROVIDER:
        authorized = booking.provider_id == current_user_id

    elif current_user_role == UserRole.CUSTOMER:
        task = db.get(Task, booking.task_id)
        authorized = (
            task is not None
            and task.customer_id == current_user_id
        )

    elif current_user_role == UserRole.ADMIN:
        authorized = True

    else:
        authorized = False

    if not authorized:
        raise PermissionError("You are not allowed to view this booking.")

    events = list(
        db.scalars(
            select(BookingEvent)
            .where(BookingEvent.booking_id == booking_id)
            .order_by(BookingEvent.occurred_at.asc())
        ).all()
    )

    return booking, events