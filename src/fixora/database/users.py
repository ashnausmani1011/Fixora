import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base
from fixora.database.enums import PreferredLanguage, UserRole


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            native_enum=False,
            length=20,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    preferred_language: Mapped[PreferredLanguage] = mapped_column(
        Enum(
            PreferredLanguage,
            native_enum=False,
            length=7,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
        default=PreferredLanguage.ENGLISH,
    )
    default_locality: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )
    default_lat: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    default_lng: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    is_synthetic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
