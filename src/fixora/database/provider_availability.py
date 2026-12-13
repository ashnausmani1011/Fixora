import uuid
from datetime import time

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    Time,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base


class ProviderAvailability(Base):
    __tablename__ = "provider_availability"

    __table_args__ = (
        CheckConstraint(
            "weekday BETWEEN 1 AND 7",
            name="weekday_range",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="valid_time_interval",
        ),
    )

    provider_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("providers.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    weekday: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )
    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )
