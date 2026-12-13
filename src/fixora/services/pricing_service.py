"""Transparent, indicative Fixora service price ranges for the demo workflow."""

_SERVICE_RANGES = (
    (("electrician", "locksmith"), 299, 1299),
    (("plumb",), 299, 1499),
    (("ac service", "air conditioner"), 499, 2499),
    (("carpenter",), 399, 1999),
    (("painter",), 799, 4999),
    (("clean",), 799, 4999),
    (("appliance", "washing machine", "refrigerator", "fridge"), 399, 2499),
    (("pest",), 799, 2999),
    (("queue",), 199, 1499),
    (("document",), 149, 599),
    (("delivery", "courier", "parcel", "gift"), 99, 999),
    (("car wash", "car care", "vehicle"), 299, 1999),
    (("assistant", "shopping", "airport", "pet", "form"), 399, 2499),
    (("emergency",), 499, 1999),
    (("haircut", "facial", "manicure", "beauty"), 499, 2499),
    (("tutor", "homework"), 299, 1199),
    (("elder", "companion"), 399, 1999),
    (("maid", "babysit"), 399, 2499),
)

_DURATION_RANGES = (
    (("electrician", "plumb", "locksmith"), 45, 120),
    (("ac service", "appliance", "car service"), 60, 180),
    (("clean", "pest", "beauty", "haircut", "facial", "manicure"), 60, 240),
    (("queue",), 60, 360),
    (("delivery", "courier", "parcel", "gift", "document"), 30, 120),
    (("tutor", "homework"), 60, 60),
    (("assistant", "shopping", "airport", "pet", "form", "errand"), 60, 480),
    (("elder", "companion", "maid", "babysit"), 60, 480),
)


def estimate_cost(category_name: str | None) -> dict:
    """Return an indicative INR range; the provider confirms the final quote."""
    normalized = (category_name or "").casefold()
    low, high = 299, 1499
    for keywords, minimum, maximum in _SERVICE_RANGES:
        if any(keyword in normalized for keyword in keywords):
            low, high = minimum, maximum
            break

    return {
        "currency": "INR",
        "estimated_min": low,
        "estimated_max": high,
        "actual_total": None,
        "status": "estimate_only",
    }


def estimate_duration(category_name: str | None) -> dict:
    normalized = (category_name or "").casefold()
    for keywords, minimum, maximum in _DURATION_RANGES:
        if any(keyword in normalized for keyword in keywords):
            return {"min_minutes": minimum, "max_minutes": maximum}
    return {"min_minutes": 30, "max_minutes": 180}

# ===== ADD BELOW EXISTING CODE =====

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fixora.database.bookings import Booking
from fixora.database.pricing import Coupon, PriceQuote
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User 

EMERGENCY_SURCHARGE = 100.0
PRICE_LOCK_TTL = timedelta(minutes=15)


def _category_name_for_task(db: Session, task: Task) -> str:
    cat = db.get(ServiceCategory, task.category_id)
    return cat.name if cat else ""


def _completed_bookings_count(db: Session, customer_id: UUID) -> int:
    return db.scalar(
        select(func.count(Booking.id))
        .join(Task, Task.id == Booking.task_id)
        .where(Task.customer_id == customer_id, Booking.status == "completed")
    ) or 0


def _evaluate_coupon(
    db: Session,
    customer_id: UUID,
    code: str,
    base_min: float,
) -> tuple[float, str]:
    """Return (discount_amount, reason). Raises ValueError if invalid."""
    coupon = db.scalar(
        select(Coupon).where(Coupon.code == code, Coupon.active.is_(True))
    )
    if coupon is None:
        raise ValueError(f"Coupon {code} is not valid.")
    if coupon.max_uses is not None and coupon.uses >= coupon.max_uses:
        raise ValueError(f"Coupon {code} has reached its usage limit.")
    if base_min < coupon.min_booking_value:
        raise ValueError(
            f"Coupon {code} needs minimum ₹{coupon.min_booking_value:.0f} booking."
        )

    if coupon.kind == "first_booking":
        if _completed_bookings_count(db, customer_id) > 0:
            raise ValueError("First-booking coupon is only valid on your first booking.")
    elif coupon.kind == "loyalty":
        if _completed_bookings_count(db, customer_id) < 5:
            raise ValueError("Loyalty coupon unlocks after 5 completed bookings.")
    # kind == "flat" or "demo" — no eligibility checks (for demo & basic offers)

    raw = coupon.flat_off
    if coupon.percent_off:
        raw += base_min * coupon.percent_off / 100.0
    if coupon.max_discount_cap is not None:
        raw = min(raw, coupon.max_discount_cap)
    return raw, f"{code} applied — ₹{raw:.0f} off."


def create_price_quote(
    db: Session,
    *,
    task_id: UUID,
    customer_id: UUID,
    coupon_code: str | None = None,
    is_emergency: bool = False,
) -> PriceQuote:
    """Lock a price. Enforces: emergency=no discount; single coupon; cap at base."""
    task = db.get(Task, task_id)
    if task is None:
        raise LookupError("Task not found.")
    if task.customer_id != customer_id:
        raise PermissionError("Not your task.")

    category_name = _category_name_for_task(db, task)
    estimate = estimate_cost(category_name)
    base_min = float(estimate["estimated_min"])
    base_max = float(estimate["estimated_max"])

    if is_emergency:
        quote = PriceQuote(
            task_id=task_id, customer_id=customer_id, category_name=category_name,
            base_min=base_min, base_max=base_max,
            discount_amount=0.0, emergency_surcharge=EMERGENCY_SURCHARGE,
            final_min=base_min + EMERGENCY_SURCHARGE,
            final_max=base_max + EMERGENCY_SURCHARGE,
            coupon_code=None, is_emergency=True,
            reason=(
                f"Emergency booking — no discounts. ₹{EMERGENCY_SURCHARGE:.0f} "
                f"emergency surcharge is paid directly to your provider."
            ),
            expires_at=datetime.now(UTC) + PRICE_LOCK_TTL,
        )
        db.add(quote); db.commit(); db.refresh(quote)
        return quote

    discount = 0.0
    reason = "Price locked for 15 minutes."
    applied_code = None
    if coupon_code:
        discount, reason = _evaluate_coupon(db, customer_id, coupon_code, base_min)
        discount = min(discount, base_min)  # cap at base price
        applied_code = coupon_code
        # Bump usage only after successful quote
        coupon = db.scalar(select(Coupon).where(Coupon.code == coupon_code))
        if coupon:
            coupon.uses += 1

    quote = PriceQuote(
        task_id=task_id, customer_id=customer_id, category_name=category_name,
        base_min=base_min, base_max=base_max,
        discount_amount=discount, emergency_surcharge=0.0,
        final_min=max(0.0, base_min - discount),
        final_max=max(0.0, base_max - discount),
        coupon_code=applied_code, is_emergency=False, reason=reason,
        expires_at=datetime.now(UTC) + PRICE_LOCK_TTL,
    )
    db.add(quote); db.commit(); db.refresh(quote)
    return quote


def get_active_quote(db: Session, task_id: UUID) -> PriceQuote | None:
    return db.scalar(
        select(PriceQuote)
        .where(PriceQuote.task_id == task_id)
        .order_by(PriceQuote.created_at.desc())
    )