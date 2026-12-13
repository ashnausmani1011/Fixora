from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import ProviderVerificationStatus
from fixora.database.providers import Provider
from fixora.database.tasks import Task
from fixora.services.dispatch_service import _create_next_offer_batch
from fixora.services.firebase_notification_service import send_user_notification

def respond_to_booking(
    db: Session,
    booking_id: UUID,
    provider_id: UUID,
    decision: str,
) -> Booking:
    """Allow an approved provider to accept or decline their proposed booking."""

    if decision not in ("accepted", "declined"):
        raise ValueError("Invalid booking decision.")

    initial_booking = db.get(Booking, booking_id)
    if initial_booking is None:
        raise LookupError("Booking not found.")

    task = db.scalar(select(Task).where(Task.id == initial_booking.task_id).with_for_update())
    if task is None:
        raise LookupError("Task not found.")

    booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
    if booking is None:
        raise LookupError("Booking not found.")

    if booking.provider_id != provider_id:
        raise PermissionError("This booking does not belong to you.")

    provider = db.get(Provider, provider_id)

    if provider is None:
        raise LookupError("Provider not found.")

    if provider.verification_status != ProviderVerificationStatus.APPROVED:
        raise PermissionError("Your provider identity must be approved before accepting bookings.")

    # FIX: proposed + waiting_customer_choice dono se Accept ho sake
    # warna customer ke Select ka wait karte karte offer expire ho jaata tha
    if booking.status not in ("proposed", "waiting_customer_choice"):
        raise ValueError("Only proposed bookings can be accepted or declined.")

    if decision == "accepted":
        another_accepted = db.scalar(
            select(Booking.id)
            .where(
                Booking.task_id == booking.task_id,
                Booking.id != booking.id,
                Booking.status.in_(("accepted", "on_the_way", "in_progress", "completed")),
            )
            .limit(1)
        )
        if another_accepted:
            raise ValueError("Another provider has already accepted this request.")

    booking.status = decision

    event = BookingEvent(
        booking_id=booking.id,
        event_type=decision,
        actor_user_id=provider_id,
    )

    db.add(event)
    db.flush()

    next_offers = []
    if decision == "accepted":
        # FIX: task bhi accepted dikhe, sirf matched nahi
        task.status = "accepted"
        siblings = db.scalars(
            select(Booking).where(
                Booking.task_id == task.id,
                Booking.id != booking.id,
                Booking.status.in_(("proposed", "waiting_customer_choice")),
            )
        ).all()
        for sibling in siblings:
            sibling.status = "not_selected"
            db.add(
                BookingEvent(
                    booking_id=sibling.id,
                    event_type="another_provider_accepted",
                    actor_user_id=provider_id,
                )
            )
    else:
        # Decline hua to baaki waiting options check karo
        waiting_choice = db.scalar(
            select(Booking.id)
            .where(
                Booking.task_id == task.id,
                Booking.id != booking.id,
                Booking.status == "waiting_customer_choice",
            )
            .limit(1)
        )
        if not waiting_choice:
            # Task ko wapas pending karo taaki next batch ban sake
            if task.status not in ("pending", "matched"):
                task.status = "pending"
            next_offers = _create_next_offer_batch(db, task)

    # FIX: pehle commit, phir notification - notification fail hone par Accept rollback nahi hoga
    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise

    # Notifications alag se - fail bhi hui to Accept pakka rahega
    try:
        send_user_notification(
            db,
            task.customer_id,
            "Provider accepted" if decision == "accepted" else "Provider unavailable",
            (
                "Your selected Fixora provider accepted. Tracking is now available."
                if decision == "accepted"
                else (
                    "Your selected provider declined. Choose another recommended "
                    "provider in My Tasks."
                )
            ),
        )
        for offer in next_offers:
            send_user_notification(
                db,
                offer.provider_id,
                "New Fixora provider option",
                "A customer may choose you for a service request. Check your provider dashboard.",
            )
    except Exception:
        pass

    return booking