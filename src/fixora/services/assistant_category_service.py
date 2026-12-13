
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fixora.database.service_categories import ServiceCategory


def resolve_service_category(
    db: Session,
    category_name: str | None,
) -> ServiceCategory | None:
    """Resolve an extracted service name to an active database category."""

    if not category_name or not category_name.strip():
        return None

    normalized_name = category_name.strip().casefold()

    return db.scalar(
        select(ServiceCategory).where(
            ServiceCategory.active.is_(True),
            func.lower(ServiceCategory.name) == normalized_name,
        )
    )
