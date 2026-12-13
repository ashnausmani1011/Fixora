from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.provider_skills import ProviderSkill
from fixora.database.service_categories import ServiceCategory

def add_provider_skill(
    db: Session,
    provider_id: UUID,
    category_id: UUID,
    experience_level: int,
) -> ProviderSkill:
    """Add a service skill to a provider's profile."""

    # FIX: string me aaye to bhi handle ho jaye - frontend se kabhi "2" aa jaata hai
    try:
        experience_level = int(experience_level)
    except (TypeError, ValueError):
        raise ValueError("Experience level must be between 1 and 3.")

    if experience_level not in (1, 2, 3):
        raise ValueError("Experience level must be between 1 and 3.")

    category = db.scalar(
        select(ServiceCategory).where(
            ServiceCategory.id == category_id,
            ServiceCategory.active.is_(True),
        )
    )

    if category is None:
        raise ValueError("Selected service category is not available.")

    existing_skill = db.get(
        ProviderSkill,
        (provider_id, category_id),
    )

    # FIX: pehle se hai to error mat do, update kar do
    if existing_skill is not None:
        existing_skill.experience_level = experience_level
        try:
            db.commit()
            db.refresh(existing_skill)
        except Exception:
            db.rollback()
            raise
        return existing_skill

    skill = ProviderSkill(
        provider_id=provider_id,
        category_id=category_id,
        experience_level=experience_level,
    )

    try:
        db.add(skill)
        db.commit()
        db.refresh(skill)
    except Exception:
        db.rollback()
        raise

    return skill