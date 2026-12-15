"""Live provider offer dispatch for customer-created Fixora tasks."""

from __future__ import annotations

import math
import os
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import ProviderVerificationStatus, UserRole
from fixora.database.provider_availability import ProviderAvailability
from fixora.database.provider_skills import ProviderSkill
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.firebase_notification_service import send_user_notification

INDIA_TZ = ZoneInfo("Asia/Kolkata")
OFFER_LIFETIME = timedelta(minutes=10)

# Demo dispatch can accept bookings at any hour. Set this to "false" in a
# production marketplace that must strictly enforce each provider's roster.
FIXORA_24_7_DISPATCH = os.getenv("FIXORA_24_7_DISPATCH", "true").strip().lower() in {
    "1", "true", "yes", "on"
}

# Legacy/public catalogue labels mapped to the closest canonical skill so
# older category rows do not silently produce zero candidates.
SERVICE_SKILL_FALLBACKS = {
    "cleaning": ("deep cleaning",),
    "delivery": ("parcel delivery",),
    "form filling": ("form filling help",),
    "shopping": ("shopping help",),
    "full-day assistant": ("everyday errand",),
    "vehicle assistance": ("car service drop", "car wash"),
    "bike wash": ("car wash",),
    "car wash pick & drop": ("car wash",),
    "puc / insurance / fastag": ("puc / pollution check",),
    "petrol / cng fill": ("fuel delivery",),
}
_OPEN_BOOKING_STATUSES = (
    "waiting_customer_choice",
    "proposed",
    "accepted",
    "on_the_way",
    "in_progress",
)
_FINAL_BOOKING_STATUSES = ("completed", "declined", "expired", "not_selected")

def _aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)

def _distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    if None in (lat1, lng1, lat2, lng2):
        return 0.0
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    value = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(value), math.sqrt(max(0.0, 1 - value)))

def _provider_candidates(db: Session, task: Task) -> list[tuple[Provider, User, int, float, str]]:
    local_start = _aware_utc(task.window_start).astimezone(INDIA_TZ)
    local_end = local_start + timedelta(minutes=task.duration_min)
    weekday = local_start.isoweekday()
    category = db.get(ServiceCategory, task.category_id)
    category_name = category.name.casefold() if category else ""
    fallback_names = SERVICE_SKILL_FALLBACKS.get(category_name, ())
    skill_category_ids = [task.category_id]
    if fallback_names:
        skill_category_ids.extend(
            db.scalars(
                select(ServiceCategory.id).where(
                    ServiceCategory.name.in_(fallback_names)
                )
            ).all()
        )

    eligible = db.execute(
        select(Provider, User, ProviderSkill.experience_level)
        .join(User, User.id == Provider.user_id)
        .join(ProviderSkill, ProviderSkill.provider_id == Provider.user_id)
        .where(
            ProviderSkill.category_id.in_(skill_category_ids),
            Provider.verification_status == ProviderVerificationStatus.APPROVED,
            User.role == UserRole.PROVIDER,
            User.is_synthetic.is_(False),
        )
    ).all()
    if not eligible:
        return []

    provider_ids = [provider.user_id for provider, _user, _level in eligible]
    schedule_rows = [] if FIXORA_24_7_DISPATCH else db.scalars(
        select(ProviderAvailability).where(ProviderAvailability.provider_id.in_(provider_ids))
    ).all()
    schedules: dict[object, list[ProviderAvailability]] = {}
    for row in schedule_rows:
        schedules.setdefault(row.provider_id, []).append(row)

    existing = db.scalars(
        select(Booking).where(
            Booking.task_id == task.id,
            Booking.status.in_((*_OPEN_BOOKING_STATUSES, *_FINAL_BOOKING_STATUSES)),
        )
    ).all()
    attempted_ids = {booking.provider_id for booking in existing if booking.status != 'not_selected'}
    occupied = db.scalars(
        select(Booking).where(
            Booking.provider_id.in_(provider_ids),
            Booking.status.in_(_OPEN_BOOKING_STATUSES),
        )
    ).all()
    task_start = _aware_utc(task.window_start)
    task_end = _aware_utc(task.window_end)
    occupied_providers = {
        booking.provider_id
        for booking in occupied
        if booking.task_id != task.id
        and _aware_utc(booking.scheduled_start) < task_end
        and _aware_utc(booking.scheduled_end) > task_start
    }

    candidates: list[tuple[Provider, User, int, float, str]] = []
    for provider, user, experience in eligible:
        if provider.user_id in attempted_ids or provider.user_id in occupied_providers:
            continue
        distance = _distance_km(
            task.pickup_lat, task.pickup_lng, provider.base_lat, provider.base_lng
        )
        if provider.service_radius_km and provider.service_radius_km > 0 and distance > provider.service_radius_km:
            continue

        provider_schedules = schedules.get(provider.user_id, [])
        matching_day = [item for item in provider_schedules if item.weekday == weekday]
        availability_basis = "24x7_demo_override" if FIXORA_24_7_DISPATCH else "schedule"
        if not FIXORA_24_7_DISPATCH and provider_schedules:
            if not any(
                item.start_time <= local_start.timetz().replace(tzinfo=None)
                and item.end_time >= local_end.timetz().replace(tzinfo=None)
                for item in matching_day
            ):
                continue
        elif not provider_schedules:
            availability_basis = "schedule_not_set"

        candidates.append((provider, user, experience, distance, availability_basis))

    requirements = task.special_requirements or {}
    emergency = requirements.get("emergency_express") or requirements.get("emergency") or {}
    is_express = bool(
        emergency is True
        or (isinstance(emergency, dict) and emergency.get("enabled"))
        or requirements.get("express_30_min")
    )
    candidates.sort(
        key=lambda item: (
            -int(is_express),  # Express jobs are dispatched ahead of standard jobs.
            -((item[0].rating_sum / item[0].rating_count) if item[0].rating_count else 4.7),
            item[3],
            -item[2],
        )
    )
    return candidates

def _create_next_offer_batch(db: Session, task: Task) -> list[Booking]:
    if task.status not in {"pending", "matched"}:
        return []
    already_waiting = db.scalar(
        select(Booking.id)
        .where(
            Booking.task_id == task.id,
            Booking.status.in_(("proposed", "waiting_customer_choice")),
        )
        .limit(1)
    )
    accepted = db.scalar(
        select(Booking.id)
        .where(
            Booking.task_id == task.id,
            Booking.status.in_(("accepted", "on_the_way", "in_progress", "completed")),
        )
        .limit(1)
    )
    if already_waiting or accepted:
        return []

    category = db.get(ServiceCategory, task.category_id)
    duration = max(1, task.duration_min)
    start = _aware_utc(task.window_start)
    end = start + timedelta(minutes=duration)
    created: list[Booking] = []
    for rank, (provider, _user, experience, distance, availability_basis) in enumerate(
        _provider_candidates(db, task), start=1
    ):
        rating = provider.rating_sum / provider.rating_count if provider.rating_count else 4.7
        score = max(
            0.0,
            min(
                1.0,
                0.52 * (1 - distance / max(provider.service_radius_km or 1, 1))
                + 0.32 * rating / 5
                + 0.16 * (experience or 1) / 3,
            ),
        )
        booking = Booking(
            task_id=task.id,
            provider_id=provider.user_id,
            scheduled_start=start,
            scheduled_end=end,
            status="waiting_customer_choice",
            match_score=round(score, 4),
            explanation={
                "algorithm": "Fixora live dispatch",
                "offer_rank": rank,
                "selection_expires_at": (datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
                "distance_km": round(distance, 1),
                "rating": round(rating, 2),
                "experience_level": experience,
                "availability_basis": availability_basis,
                "category_name": category.name if category else "Service",
                "emergency_express": bool(
                    (task.special_requirements or {}).get("express_30_min")
                    or (isinstance((task.special_requirements or {}).get("emergency_express"), dict)
                        and (task.special_requirements or {}).get("emergency_express", {}).get("enabled"))
                ),
                "arrival_target_minutes": 30 if (
                    (task.special_requirements or {}).get("express_30_min")
                    or (isinstance((task.special_requirements or {}).get("emergency_express"), dict)
                        and (task.special_requirements or {}).get("emergency_express", {}).get("enabled"))
                ) else None,
            },
            run_id=None,
        )
        db.add(booking)
        db.flush()
        db.add(BookingEvent(booking_id=booking.id, event_type="created", actor_user_id=None))
        created.append(booking)

    if created:
        task.status = "matched"
    return created

def dispatch_task_offers(db: Session, task_id) -> list[Booking]:
    """Offer a new task to all eligible verified providers, ordered by fit."""
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
    if task is None:
        return []
    created = _create_next_offer_batch(db, task)
    if created:
        db.commit()  # FIX: pehle commit hi nahi ho raha tha
        for b in created:
            db.refresh(b)
        notify_new_offers(db, created)  # FIX: provider ko notify karo
    return created

def select_provider_offer(db: Session, booking_id, customer_id) -> Booking:
    """Let the task owner choose one of the recommended providers."""
    initial_booking = db.get(Booking, booking_id)
    if initial_booking is None:
        raise LookupError("Provider option not found.")
    task = db.scalar(select(Task).where(Task.id == initial_booking.task_id).with_for_update())
    if task is None:
        raise LookupError("Task not found.")
    booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
    if booking is None:
        raise LookupError("Provider option not found.")
    if task.customer_id != customer_id:
        raise PermissionError("This provider option is not part of your request.")
    if booking.status != "waiting_customer_choice":
        raise ValueError("This provider option is no longer available.")
    accepted = db.scalar(
        select(Booking.id)
        .where(
            Booking.task_id == task.id,
            Booking.status.in_(("accepted", "on_the_way", "in_progress", "completed")),
        )
        .limit(1)
    )
    if accepted:
        raise ValueError("A provider has already accepted this request.")

    # Once the customer chooses one provider, close the other shortlist options.
    # They remain eligible for a later automatic reassignment if the selected provider
    # does not respond within the ten-minute acceptance window.
    other_options = db.scalars(
        select(Booking).where(
            Booking.task_id == task.id,
            Booking.id != booking.id,
            Booking.status == "waiting_customer_choice",
        ).with_for_update()
    ).all()
    for option in other_options:
        option.status = "not_selected"
        db.add(BookingEvent(
            booking_id=option.id,
            event_type="not_selected",
            actor_user_id=customer_id,
        ))

    booking.status = "proposed"
    explanation = dict(booking.explanation or {})
    explanation["offer_expires_at"] = (datetime.now(UTC) + OFFER_LIFETIME).isoformat()
    explanation["customer_selected_at"] = datetime.now(UTC).isoformat()
    booking.explanation = explanation
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type="customer_selected_provider",
            actor_user_id=customer_id,
        )
    )
    db.commit()
    db.refresh(booking)
    send_user_notification(
        db,
        booking.provider_id,
        "Fixora request selected for you",
        "A customer selected your profile. Accept or decline this request within ten minutes.",
    )
    return booking

def expire_stale_offers(db: Session) -> int:
    """Expire unanswered ten-minute offers and move the task to the next provider batch."""
    now = datetime.now(UTC)
    candidate_task_ids = set(
        db.scalars(
            select(Booking.task_id).where(
                Booking.status.in_(("proposed", "waiting_customer_choice"))
            )
        ).all()
    )
    stale: list[Booking] = []
    notified_providers: list[Booking] = []
    next_offers: list[Booking] = []
    for task_id in candidate_task_ids:
        task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
        if task is None:
            continue
        bookings = db.scalars(
            select(Booking)
            .where(
                Booking.task_id == task_id,
                Booking.status.in_(("proposed", "waiting_customer_choice")),
            )
            .with_for_update()
        ).all()
        task_expired: list[Booking] = []
        for booking in bookings:
            key = "offer_expires_at" if booking.status == "proposed" else "selection_expires_at"
            raw_expiry = (booking.explanation or {}).get(key)
            if not raw_expiry:
                continue
            try:
                expiry = datetime.fromisoformat(raw_expiry.replace("Z", "+00:00"))
            except (TypeError, ValueError):  # FIX: pehle galat syntax tha
                continue
            if _aware_utc(expiry) <= now:
                was_provider_offer = booking.status == "proposed"
                booking.status = "expired"
                task_expired.append(booking)
                stale.append(booking)
                if was_provider_offer:
                    notified_providers.append(booking)
                db.add(
                    BookingEvent(
                        booking_id=booking.id,
                        event_type="expired",
                        actor_user_id=None,
                    )
                )
        if task_expired:
            db.flush()
            next_offers.extend(_create_next_offer_batch(db, task))

    if stale:
        db.commit()
        for booking in notified_providers:
            send_user_notification(
                db,
                booking.provider_id,
                "Offer expired",
                "This Fixora request was sent to the next available provider.",
            )
        for booking in next_offers:
            send_user_notification(
                db,
                booking.provider_id,
                "New Fixora provider option",
                "A customer may choose you for a service request. Check your provider dashboard.",
            )
    return len(stale)

def notify_new_offers(db: Session, bookings: list[Booking]) -> None:
    for booking in bookings:
        send_user_notification(
            db,
            booking.provider_id,
            "New Fixora request",
            "A new service request is waiting in your provider dashboard.",
        )