
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

# Import all models so SQLAlchemy registers their tables.
from fixora.database.algorithm_runs import AlgorithmRun  # noqa: F401
from fixora.database.assistant_conversations import AssistantConversation  # noqa: F401
from fixora.database.base import Base
from fixora.database.booking_events import BookingEvent  # noqa: F401
from fixora.database.booking_locations import BookingLocation  # noqa: F401
from fixora.database.bookings import Booking
from fixora.database.device_tokens import DeviceToken  # noqa: F401
from fixora.database.llm_calls import LLMCall
from fixora.database.provider_availability import ProviderAvailability
from fixora.database.provider_identity_documents import ProviderIdentityDocument  # noqa: F401
from fixora.database.provider_skills import ProviderSkill
from fixora.database.providers import Provider  # noqa: F401
from fixora.database.service_categories import ServiceCategory  # noqa: F401
from fixora.database.tasks import Task  # noqa: F401
from fixora.database.users import User


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_all_fourteen_database_tables_exist(db_session):
    inspector = inspect(db_session.bind)

    expected_tables = {
        "users",
        "providers",
        "service_categories",
        "provider_skills",
        "provider_availability",
        "tasks",
        "bookings",
        "booking_events",
        "algorithm_runs",
        "llm_calls",
        "provider_identity_documents",
        "booking_locations",
        "device_tokens",
        "assistant_conversations",
        "coupons",
        "price_quotes",
        "sos_alerts",
    }

    assert set(inspector.get_table_names()) == expected_tables


def test_user_model_columns():
    expected_columns = {
        "id",
        "role",
        "email",
        "password_hash",
        "name",
        "preferred_language",
        "default_locality",
        "default_lat",
        "default_lng",
        "is_synthetic",
        "created_at",
    }

    assert set(User.__table__.columns.keys()) == expected_columns


def test_provider_skill_has_composite_primary_key():
    primary_key = ProviderSkill.__table__.primary_key

    assert set(primary_key.columns.keys()) == {
        "provider_id",
        "category_id",
    }


def test_provider_availability_has_weekday_constraint():
    constraints = ProviderAvailability.__table__.constraints

    check_names = {
        constraint.name
        for constraint in constraints
        if constraint.__class__.__name__ == "CheckConstraint"
    }

    assert "ck_provider_availability_weekday_range" in check_names
    assert "ck_provider_availability_valid_time_interval" in check_names


def test_bookings_required_index_exists():
    index_names = {
        index.name
        for index in Booking.__table__.indexes
    }

    assert "ix_bookings_provider_scheduled_start" in index_names


def test_provider_skills_required_index_exists():
    index_names = {
        index.name
        for index in ProviderSkill.__table__.indexes
    }

    assert "ix_provider_skills_category_id" in index_names


def test_llm_calls_task_foreign_key():
    foreign_keys = {
        fk.target_fullname
        for fk in LLMCall.__table__.c.task_id.foreign_keys
    }

    assert "tasks.id" in foreign_keys
