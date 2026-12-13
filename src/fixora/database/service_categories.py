
import uuid

from sqlalchemy import JSON, Boolean, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base


class ServiceCategory(Base):
    __tablename__ = "service_categories"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    default_duration_min: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    requires_extra_review: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    keywords: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
