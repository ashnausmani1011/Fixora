import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        Index(
            "ix_bookings_provider_scheduled_start",
            "provider_id",
            "scheduled_start",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("tasks.id"),
        nullable=False,
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("providers.user_id"),
        nullable=False,
    )
    scheduled_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    scheduled_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    match_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    explanation: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        nullable=True,
    )
