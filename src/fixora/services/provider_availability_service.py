from datetime import time
from uuid import UUID

from sqlalchemy.orm import Session

from fixora.database.provider_availability import ProviderAvailability
from fixora.services.provider_service import get_or_create_provider_profile

def _parse_time(value) -> time:
    # FIX: "09:00" ya "09:00:00" string bhi aa sakti hai
    if isinstance(value, time):
        return value
    if isinstance(value, str):
        parts = value.strip().split(":")
        try:
            h = int(parts[0])
            m = int(parts[1]) if len(parts) > 1 else 0
            s = int(parts[2]) if len(parts) > 2 else 0
            return time(hour=h, minute=m, second=s)
        except (ValueError, IndexError):
            raise ValueError("Invalid time format. Use HH:MM.")
    raise ValueError("Invalid time format. Use HH:MM.")

def _normalize_weekday(weekday) -> int:
    # FIX: frontend 0=Sunday...6=Saturday bhejta hai, DB 1=Mon...7=Sun chahti hai
    try:
        w = int(weekday)
    except (TypeError, ValueError):
        raise ValueError("Weekday must be between 1 and 7.")
    # 0 = Sunday (JS style) -> 7 (isoweekday style)
    if w == 0:
        return 7
    if 1 <= w <= 7:
        return w
    raise ValueError("Weekday must be between 1 and 7.")

def set_provider_availability(
    db: Session,
    provider_id: UUID,
    weekday: int,
    start_time: time,
    end_time: time,
) -> ProviderAvailability:
    """Create or update a provider's availability for one weekday."""

    weekday = _normalize_weekday(weekday)
    start_time = _parse_time(start_time)
    end_time = _parse_time(end_time)

    if end_time <= start_time:
        raise ValueError("End time must be after start time.")

    # Older provider accounts may predate automatic profile creation.
    # Repair them here too so every availability save can proceed safely.
    get_or_create_provider_profile(db, provider_id)

    availability = db.get(
        ProviderAvailability,
        (provider_id, weekday),
    )

    if availability is None:
        availability = ProviderAvailability(
            provider_id=provider_id,
            weekday=weekday,
            start_time=start_time,
            end_time=end_time,
        )
        db.add(availability)
    else:
        availability.start_time = start_time
        availability.end_time = end_time

    try:
        db.commit()
        db.refresh(availability)
    except Exception:
        db.rollback()
        raise

    return availability