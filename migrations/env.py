import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

from fixora.database.algorithm_runs import AlgorithmRun  # noqa: F401
from fixora.database.assistant_conversations import AssistantConversation  # noqa: F401
from fixora.database.base import Base
from fixora.database.booking_events import BookingEvent  # noqa: F401
from fixora.database.booking_locations import BookingLocation  # noqa: F401
from fixora.database.bookings import Booking  # noqa: F401
from fixora.database.device_tokens import DeviceToken  # noqa: F401
from fixora.database.llm_calls import LLMCall  # noqa: F401
from fixora.database.provider_availability import ProviderAvailability  # noqa: F401
from fixora.database.provider_identity_documents import ProviderIdentityDocument  # noqa: F401
from fixora.database.provider_skills import ProviderSkill  # noqa: F401
from fixora.database.providers import Provider  # noqa: F401
from fixora.database.service_categories import ServiceCategory  # noqa: F401
from fixora.database.sos_alerts import SOSAlert  # noqa: F401
from fixora.database.tasks import Task  # noqa: F401
from fixora.database.users import User  # noqa: F401

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option(
    "sqlalchemy.url",
    DATABASE_URL.replace("%", "%%"),
)


target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
