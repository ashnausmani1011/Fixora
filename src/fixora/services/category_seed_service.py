"""Canonical 46-service Fixora marketplace catalog."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.service_categories import ServiceCategory

# (display name, typical duration in minutes)
DEFAULT_CATEGORIES = (
    ("Electrician", 60),
    ("Plumber", 60),
    ("AC Service", 90),
    ("Carpenter", 90),
    ("Painter", 120),
    ("Deep Cleaning", 180),
    ("Appliance Repair", 90),
    ("Pest Control", 90),
    ("Document Delivery", 45),
    ("Parcel Delivery", 45),
    ("Gift Delivery", 45),
    ("Medicine Delivery", 45),
    ("Essentials Delivery", 45),
    ("Print/Xerox/Courier", 60),
    ("Bank Queue", 120),
    ("Aadhaar Center Queue", 120),
    ("Passport Office Queue", 120),
    ("RTO Queue", 120),
    ("Hospital Queue", 120),
    ("Temple Queue", 120),
    ("Ticket Counter Queue", 120),
    ("Any Office Queue", 120),
    ("Car Wash", 45),
    ("Car Service Drop", 180),
    ("Fuel Delivery", 60),
    ("PUC / Pollution Check", 90),
    ("Car Pickup / Drop", 120),
    ("Shopping Help", 120),
    ("Form Filling Help", 90),
    ("Airport Pickup", 120),
    ("Courier Receive", 60),
    ("Pet to Vet", 120),
    ("Everyday Errand", 120),
    ("Emergency Electrician", 60),
    ("Emergency Plumber", 60),
    ("Emergency Locksmith", 60),
    ("Urgent Home Issue", 60),
    ("Haircut at Home", 90),
    ("Facial at Home", 90),
    ("Manicure at Home", 90),
    ("Home Tutor", 60),
    ("Homework Help", 60),
    ("Hospital Companion", 180),
    ("Market Companion", 120),
    ("Maid Booking", 240),
    ("Babysitter Booking", 180),
)

# Renames preserve existing category IDs and therefore keep historical tasks
# and provider skills attached to the corresponding Fixora service.
ALIASES = {
    "Medicine / Grocery Delivery": "Medicine Delivery",
    "Print / Xerox / Courier": "Print/Xerox/Courier",
    "Aadhaar Centre Queue": "Aadhaar Center Queue",
}


def seed_service_categories(db: Session) -> int:
    """Ensure exactly the canonical services are active, retaining old rows for history."""
    existing_rows = db.scalars(select(ServiceCategory)).all()
    existing = {row.name.casefold(): row for row in existing_rows}
    canonical_names = {name.casefold() for name, _duration in DEFAULT_CATEGORIES}
    changed = False
    added = 0

    for old_name, new_name in ALIASES.items():
        old_row = existing.get(old_name.casefold())
        target_row = existing.get(new_name.casefold())
        if old_row is not None and target_row is None:
            old_row.name = new_name
            existing[new_name.casefold()] = old_row
            changed = True
        elif old_row is not None and old_row is not target_row and old_row.active:
            old_row.active = False
            changed = True

    for row in existing_rows:
        should_be_active = row.name.casefold() in canonical_names
        if row.active != should_be_active:
            row.active = should_be_active
            changed = True

    for name, duration in DEFAULT_CATEGORIES:
        row = existing.get(name.casefold())
        if row is None:
            row = ServiceCategory(
                name=name,
                default_duration_min=duration,
                requires_extra_review=False,
                active=True,
            )
            db.add(row)
            added += 1
            changed = True
            continue
        if row.name != name:
            row.name = name
            changed = True
        if row.default_duration_min != duration:
            row.default_duration_min = duration
            changed = True
        if row.requires_extra_review:
            row.requires_extra_review = False
            changed = True
        if not row.active:
            row.active = True
            changed = True

    if changed:
        db.commit()
    return added
