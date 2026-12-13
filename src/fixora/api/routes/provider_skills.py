from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.provider_skills import ProviderSkill
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.provider_service import get_or_create_provider_profile

router = APIRouter(prefix="/provider-skills", tags=["Provider Skills"])


class ServiceCatalogItem(BaseModel):
    category_id: UUID
    name: str
    default_duration_min: int


@router.get("/catalog", response_model=list[ServiceCatalogItem])
def service_catalog(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    """List active Fixora services providers can add to their skill profile."""
    get_or_create_provider_profile(db, current_user.id)
    categories = db.scalars(
        select(ServiceCategory)
        .where(ServiceCategory.active.is_(True))
        .order_by(ServiceCategory.name)
    ).all()
    return [
        ServiceCatalogItem(
            category_id=item.id,
            name=item.name,
            default_duration_min=item.default_duration_min,
        )
        for item in categories
    ]


class SkillInput(BaseModel):
    category_id: UUID
    experience_level: int = Field(ge=1, le=3)


class SkillResponse(BaseModel):
    category_id: UUID
    experience_level: int


@router.post("", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)

@router.post("", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
def add_skill(
    request: SkillInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    # Ensure provider profile exists
    get_or_create_provider_profile(db, current_user.id)

    # Check that the selected service category exists and is active
    category = db.get(ServiceCategory, request.category_id)

    if category is None or not category.active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Service category is not active.",
        )

    # Check whether this skill already exists
    existing = db.get(
        ProviderSkill,
        (current_user.id, request.category_id),
    )

    if existing:
        existing.experience_level = request.experience_level
        db.commit()
        db.refresh(existing)

        return SkillResponse(
            category_id=existing.category_id,
            experience_level=existing.experience_level,
        )

    # Create a new provider skill
    skill = ProviderSkill(
        provider_id=current_user.id,
        category_id=request.category_id,
        experience_level=request.experience_level,
    )

    db.add(skill)
    db.commit()
    db.refresh(skill)

    return SkillResponse(
        category_id=skill.category_id,
        experience_level=skill.experience_level,
    )

@router.get("/me", response_model=list[SkillResponse])
def my_skills(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    get_or_create_provider_profile(db, current_user.id)
    skills = db.scalars(
        select(ProviderSkill).where(ProviderSkill.provider_id == current_user.id)
    ).all()
    return [
        SkillResponse(category_id=s.category_id, experience_level=s.experience_level)
        for s in skills
    ]


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_skill(
    category_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    get_or_create_provider_profile(db, current_user.id)
    skill = db.get(ProviderSkill, (current_user.id, category_id))
    if not skill:
        raise HTTPException(404, "Skill not found.")
    db.delete(skill)
    db.commit()
