"""Create pricing tables and seed coupons. Safe to re-run."""
from fixora.database.base import Base
from fixora.database.session import SessionLocal, engine

# Import EVERY model so SQLAlchemy knows about all tables & FKs
from fixora.database.users import User                       # noqa: F401
from fixora.database.providers import Provider               # noqa: F401
from fixora.database.service_categories import ServiceCategory  # noqa: F401
from fixora.database.tasks import Task                       # noqa: F401
from fixora.database.bookings import Booking                 # noqa: F401
from fixora.database.booking_events import BookingEvent      # noqa: F401
from fixora.database.booking_locations import BookingLocation  # noqa: F401
from fixora.database.pricing import Coupon, PriceQuote

from sqlalchemy import select


def main():
    print("→ Creating tables…")
    Base.metadata.create_all(engine)
    print("✅ tables ready")

    db = SessionLocal()
    try:
        seeds = [
            dict(
                code="FIXORA100", kind="first_booking", flat_off=100,
                min_booking_value=299, active=True,
                description="First booking — ₹100 off (min ₹299)",
            ),
            dict(
                code="PASS10", kind="pass", percent_off=10,
                min_booking_value=0, active=True,
                description="Fixora Pass — 10% off every booking",
            ),
            dict(
                code="LOYAL25", kind="loyalty", percent_off=25,
                max_discount_cap=200, min_booking_value=0, active=True,
                description="Loyalty — 25% off, max ₹200",
            ),
        ]
        added = 0
        for data in seeds:
            exists = db.scalar(select(Coupon).where(Coupon.code == data["code"]))
            if exists is None:
                db.add(Coupon(**data))
                added += 1
        db.commit()
        print(f"✅ coupons seeded ({added} new)")
    finally:
        db.close()


if __name__ == "__main__":
    main()