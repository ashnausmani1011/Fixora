import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base


class ProviderSkill(Base):
    __tablename__ = "provider_skills"

    __table_args__ = (
        CheckConstraint(
            "experience_level BETWEEN 1 AND 3",
            name="experience_level_range",
        ),
        Index("ix_provider_skills_category_id", "category_id"),
    )

    provider_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("providers.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("service_categories.id", ondelete="CASCADE"),
        primary_key=True,
    )
    experience_level: Mapped[int] = mapped_column(Integer, nullable=False)