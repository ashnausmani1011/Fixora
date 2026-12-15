import hashlib
import hmac
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from fixora.database.booking_events import BookingEvent
from fixora.database.booking_locations import BookingLocation
from fixora.database.bookings import Booking
from fixora.database.pricing import PriceQuote          # ← NEW IMPORT
from fixora.database.tasks import Task

_ALLOWED = {
    "accepted": {"on_the_way"},
    "on_the_way": {"arrived"},
    "arrived": {"in_progress"},
    "in_progress": {"completed"},
}

def _verify_code(expected_hash: str, plain_code: str | None, stored_plain: str | None = None) -> bool:
    # FIX: agar plain code bhi stored hai to usse bhi verify karo
    # warna sirf hash se verify karo
    if stored_plain and plain_code:
        if hmac.compare_digest(str(stored_plain), str(plain_code)):
            return True
    if not expected_hash:
        return False
    received_hash = hashlib.sha256(
        (plain_code or "").encode("utf-8")
    ).hexdigest()
    return hmac.compare_digest(expected_hash, received_hash)

def advance_booking_status(
    db: Session,
    booking_id: UUID,
    provider_id: UUID,
    new_status: str,
    handoff_code: str | None = None,
    start_code: str | None = None,
    actual_cost: float | None = None,
) -> Booking:
    booking = db.scalar(select(Booking).where(Booking.id == booking_id))
    if booking is None:
        raise LookupError("Booking not found.")
    if booking.provider_id != provider_id:
        raise PermissionError("This booking does not belong to you.")

    allowed = _ALLOWED.get(booking.status, set())
    if new_status not in allowed:
        raise ValueError(
            f"Cannot change booking status from '{booking.status}' to '{new_status}'."
        )

    task = db.scalar(select(Task).where(Task.id == booking.task_id))

    if task is None and new_status == "completed":
        raise LookupError(
            "Linked task not found. Booking cannot be completed."
        )

    # FIX: on_the_way / arrived pe bhi task ka status update karo
    # warna customer ke My Tasks me task hamesha 'matched' hi dikhega
    if task is not None and new_status in ("on_the_way", "arrived"):
        task.status = new_status

    if new_status in {"in_progress", "completed"}:
        if task is not None:
            requirements = dict(task.special_requirements or {})
            if new_status == "in_progress":
                work_start = requirements.get("work_start")
                if isinstance(work_start, dict) and work_start.get("required"):
                    expected_hash = work_start.get("code_sha256", "")
                    stored_plain = work_start.get("code")
                    if not _verify_code(expected_hash, start_code, stored_plain):
                        raise ValueError(
                            "Enter the customer's correct 4-digit start OTP before beginning work."
                        )
                    work_start["verified_at"] = datetime.now(
                        timezone.utc
                    ).isoformat()
                    requirements["work_start"] = work_start
                task.status = "in_progress"
                task.special_requirements = requirements

            if new_status == "completed":
                cost_tracking = requirements.get("cost_tracking")

                # Every completed booking must store its provider's final amount.
                if actual_cost is None:
                    raise ValueError(
                        "Record the final agreed cost before completing this task."
                    )

                # Initialize cost tracking for bookings that do not have it yet.
                if not isinstance(cost_tracking, dict):
                    cost_tracking = {}

                # Preserve the existing locked-price validation.
                quote = db.scalar(
                    select(PriceQuote)
                    .where(PriceQuote.task_id == booking.task_id)
                    .order_by(PriceQuote.created_at.desc())
                )
                if quote is not None:
                    if (
                        actual_cost < quote.final_min - 0.5
                        or actual_cost > quote.final_max + 0.5
                    ):
                        raise ValueError(
                            f"Final cost ?{actual_cost:.0f} is outside the locked "
                            f"range ?{quote.final_min:.0f}??{quote.final_max:.0f}. "
                            f"The customer locked this price."
                        )

                cost_tracking["actual_total"] = round(float(actual_cost), 2)
                cost_tracking["status"] = "final_amount_recorded"
                cost_tracking["recorded_at"] = datetime.now(
                    timezone.utc
                ).isoformat()
                requirements["cost_tracking"] = cost_tracking

                # Issue a persistent digital warranty record on successful completion.
                # Stored in Task.special_requirements JSON to avoid a schema migration.
                import secrets
                warranty = requirements.get("service_warranty")
                if not isinstance(warranty, dict) or not warranty.get("token"):
                    category = db.get(__import__(
                        "fixora.database.service_categories",
                        fromlist=["ServiceCategory"]
                    ).ServiceCategory, task.category_id)
                    category_name = category.name if category else "Service"
                    token = secrets.token_urlsafe(24)
                    issued_at = datetime.now(timezone.utc)
                    warranty = {
                        "token": token,
                        "service": category_name,
                        "days": 30,
                        "issued_at": issued_at.isoformat(),
                        "expires_at": (issued_at + __import__("datetime").timedelta(days=30)).isoformat(),
                        "booking_id": str(booking.id),
                        "status": "active",
                        "qr_payload": f"fixora://warranty/{token}",
                        "revisit_eligible": True,
                    }
                requirements["service_warranty"] = warranty
                task.special_requirements = requirements

            secure_handoff = requirements.get("secure_handoff")
            if new_status == "completed" and isinstance(secure_handoff, dict) and secure_handoff.get("required"):
                expected_hash = secure_handoff.get("code_sha256", "")
                stored_plain_handoff = secure_handoff.get("code")
                if not _verify_code(expected_hash, handoff_code, stored_plain_handoff):
                    raise ValueError(
                        "Enter the correct 8-digit recipient handoff code to complete this delivery."
                    )
                secure_handoff["verified_at"] = datetime.now(
                    timezone.utc
                ).isoformat()
                requirements["secure_handoff"] = secure_handoff
            if new_status == "completed":
                task.special_requirements = requirements
                flag_modified(task, "special_requirements")
                task.status = "completed"

        db.execute(
            delete(BookingLocation).where(
                BookingLocation.booking_id == booking.id
            )
        )

    booking.status = new_status
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type=new_status,
            actor_user_id=provider_id,
        )
    )

    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise

    return booking