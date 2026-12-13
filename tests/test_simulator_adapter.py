
from datetime import UTC, date, datetime, time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fixora.database.algorithm_runs import AlgorithmRun  # noqa: F401
from fixora.database.base import Base
from fixora.database.booking_events import BookingEvent  # noqa: F401
from fixora.database.bookings import Booking  # noqa: F401
from fixora.database.enums import (
    PreferredLanguage,
    ProviderVerificationStatus,
    UserRole,
)
from fixora.database.llm_calls import LLMCall  # noqa: F401
from fixora.database.provider_availability import (
    ProviderAvailability,
)
from fixora.database.provider_skills import ProviderSkill
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.simulator_adapter import (
    build_simulation_instance,
    convert_providers,
    convert_tasks,
)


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


def create_user(db, email, role, is_synthetic=False):
    user = User(
        role=role,
        email=email,
        password_hash="test_hash",
        name="Test User",
        preferred_language=PreferredLanguage.ENGLISH,
        is_synthetic=is_synthetic,
    )
    db.add(user)
    db.flush()
    return user


def test_convert_tasks(db_session):
    customer = create_user(
        db_session,
        "customer@test.com",
        UserRole.CUSTOMER,
    )

    category = ServiceCategory(
        name="Plumbing",
        default_duration_min=60,
    )
    db_session.add(category)
    db_session.flush()

    task = Task(
        customer_id=customer.id,
        category_id=category.id,
        raw_text="Need a plumber",
        language="en",
        pickup_locality="Churchgate",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
        window_start=datetime(
            2026, 11, 16, 4, 30, tzinfo=UTC
        ),
        window_end=datetime(
            2026, 11, 16, 6, 30, tzinfo=UTC
        ),
        duration_min=60,
        status="pending",
        is_synthetic=False,
    )
    db_session.add(task)
    db_session.commit()

    customers, tasks = convert_tasks(
        db_session,
        date(2026, 11, 16),
    )

    assert len(customers) == 1
    assert len(tasks) == 1
    assert tasks[0].task_id == str(task.id)
    assert tasks[0].service_minutes == 60
    assert tasks[0].earliest_start == 600
    assert tasks[0].deadline == 720


def test_convert_providers_includes_only_approved_live_providers(
    db_session,
):
    approved_user = create_user(
        db_session,
        "approved@test.com",
        UserRole.PROVIDER,
    )

    pending_user = create_user(
        db_session,
        "pending@test.com",
        UserRole.PROVIDER,
    )

    synthetic_user = create_user(
        db_session,
        "synthetic@test.com",
        UserRole.PROVIDER,
        is_synthetic=True,
    )

    category = ServiceCategory(
        name="Electrical",
        default_duration_min=45,
    )
    db_session.add(category)
    db_session.flush()

    approved_provider = Provider(
        user_id=approved_user.id,
        service_radius_km=10,
        base_lat=18.9322,
        base_lng=72.8264,
        max_daily_minutes=480,
        rating_sum=20,
        rating_count=5,
        verification_status=ProviderVerificationStatus.APPROVED,
    )

    pending_provider = Provider(
        user_id=pending_user.id,
        service_radius_km=10,
        base_lat=18.93,
        base_lng=72.82,
        max_daily_minutes=480,
        verification_status=ProviderVerificationStatus.PENDING,
    )

    synthetic_provider = Provider(
        user_id=synthetic_user.id,
        service_radius_km=10,
        base_lat=18.93,
        base_lng=72.82,
        max_daily_minutes=480,
        verification_status=ProviderVerificationStatus.APPROVED,
    )

    db_session.add_all(
        [approved_provider, pending_provider, synthetic_provider]
    )
    db_session.flush()

    db_session.add(
        ProviderSkill(
            provider_id=approved_user.id,
            category_id=category.id,
            experience_level=3,
        )
    )

    db_session.add(
        ProviderAvailability(
            provider_id=approved_user.id,
            weekday=1,
            start_time=time(9, 0),
            end_time=time(17, 0),
        )
    )

    db_session.commit()

    providers = convert_providers(db_session)

    assert len(providers) == 1

    provider = providers[0]

    assert provider.provider_id == str(approved_user.id)
    assert provider.skills[str(category.id)] == 3
    assert provider.availability[0].weekday == 1
    assert provider.availability[0].start_minute == 540
    assert provider.availability[0].end_minute == 1020
    assert provider.rating_sum == 20
    assert provider.rating_count == 5
    assert provider.approved is True


def test_build_simulation_instance(db_session):
    instance = build_simulation_instance(
        db_session,
        planning_date=date(2026, 11, 16),
        seed=42,
    )

    assert instance.planning_date == date(2026, 11, 16)
    assert instance.seed == 42
    assert instance.customers == []
    assert instance.tasks == []
    assert instance.providers == []
    assert instance.parameters["circuity_factor"] == 1.3
    assert instance.parameters["speed_kmph"] == 30.0
