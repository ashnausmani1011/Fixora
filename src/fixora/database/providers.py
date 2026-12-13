import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base
from fixora.database.enums import ProviderVerificationStatus


class Provider(Base):
    __tablename__ = "providers"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    service_radius_km: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    base_lat: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    base_lng: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    max_daily_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    rating_sum: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    rating_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    verification_status: Mapped[ProviderVerificationStatus] = mapped_column(
        Enum(
            ProviderVerificationStatus,
            native_enum=False,
            length=10,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
        default=ProviderVerificationStatus.PENDING,
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    review_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
