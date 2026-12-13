import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Integer, String, Uuid, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base


class PriceQuote(Base):
    """Immutable snapshot of a locked price range shown to the customer."""
    __tablename__ = "price_quotes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tasks.id"), nullable=False, index=True
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id"), nullable=False
    )
    category_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    base_min: Mapped[float] = mapped_column(Float, nullable=False)
    base_max: Mapped[float] = mapped_column(Float, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    emergency_surcharge: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    final_min: Mapped[float] = mapped_column(Float, nullable=False)
    final_max: Mapped[float] = mapped_column(Float, nullable=False)
    coupon_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_emergency: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Coupon(Base):
    __tablename__ = "coupons"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    percent_off: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    flat_off: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_booking_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    max_discount_cap: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_uses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )