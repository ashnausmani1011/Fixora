import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    Integer,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from fixora.database.base import Base
from fixora.database.enums import DataSource


class AlgorithmRun(Base):
    __tablename__ = "algorithm_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    feature: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    algorithm_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    algorithm_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    parameters: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    input_summary: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    metrics: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    result: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    runtime_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    data_source: Mapped[DataSource] = mapped_column(
        Enum(
            DataSource,
            native_enum=False,
            length=10,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
