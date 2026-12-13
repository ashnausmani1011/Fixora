
from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fixora.algorithms.feasibility import RouteCheckResult, VisitTiming
from fixora.database import (  # noqa: F401
    algorithm_runs,
    booking_events,
    llm_calls,
    provider_availability,
    provider_skills,
    providers,
    service_categories,
    tasks,
    users,
)
from fixora.database.base import Base
from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.matching_service import (
    create_booking_record,
    minute_to_utc,
    persist_f2_bookings,
    persist_f3_bookings,
)
from fixora.simulator.models import (
    Location,
    SimulationInstance,
)
from fixora.simulator.models import (
    Provider as SimulatorProvider,
)
from fixora.simulator.models import (
    ProviderAvailability as SimulatorAvailability,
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


def test_minute_to_utc():
    result = minute_to_utc(
        date(2026, 11, 14),
        600,
    )

    assert result.tzinfo == UTC
    assert result.hour == 4
    assert result.minute == 30


def test_create_booking_record(db_session):
    customer_id = uuid4()
    provider_id = uuid4()
    category_id = uuid4()
    task_id = uuid4()
    run_id = uuid4()

    customer = User(
        id=customer_id,
        name="Test Customer",
        email="customer@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
    )

    provider_user = User(
        id=provider_id,
        name="Test Provider",
        email="provider@example.com",
        password_hash="test-hash",
        role=UserRole.PROVIDER,
    )

    category = ServiceCategory(
        id=category_id,
        name="Cleaning",
        default_duration_min=60,
        requires_extra_review=False,
        active=True,
    )

    db_session.add_all([
        customer,
        provider_user,
        category,
    ])
    db_session.flush()

    provider = Provider(
        user_id=provider_id,
        service_radius_km=10.0,
        base_lat=19.0760,
        base_lng=72.8777,
        max_daily_minutes=480,
    )

    task = Task(
        id=task_id,
        customer_id=customer_id,
        category_id=category_id,
        raw_text="Need home cleaning",
        language="en",
        pickup_locality="Mumbai",
        pickup_lat=19.0760,
        pickup_lng=72.8777,
        window_start=datetime(
            2026, 11, 14, 4, 30, tzinfo=UTC
        ),
        window_end=datetime(
            2026, 11, 14, 6, 30, tzinfo=UTC
        ),
        duration_min=60,
        status="pending",
    )

    db_session.add_all([provider, task])
    db_session.flush()

    booking = create_booking_record(
        db=db_session,
        task_id=task_id,
        provider_id=provider_id,
        scheduled_start=datetime(
            2026, 11, 14, 4, 30, tzinfo=UTC
        ),
        scheduled_end=datetime(
            2026, 11, 14, 5, 30, tzinfo=UTC
        ),
        match_score=0.8,
        explanation={"algorithm": "F3"},
        run_id=run_id,
    )

    db_session.commit()

    saved_booking = db_session.get(Booking, booking.id)

    assert saved_booking is not None
    assert saved_booking.status == "proposed"
    assert saved_booking.match_score == 0.8
    assert saved_booking.task_id == task_id
    assert saved_booking.provider_id == provider_id

    event = (
        db_session.query(BookingEvent)
        .filter_by(booking_id=booking.id)
        .one()
    )

    assert event.event_type == "created"
    assert event.actor_user_id is None

def test_persist_f2_bookings(db_session):
    customer_id = uuid4()
    provider_id = uuid4()
    category_id = uuid4()
    task_id = uuid4()
    run_id = uuid4()

    customer = User(
        id=customer_id,
        name="Test Customer",
        email="f2customer@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
    )

    provider_user = User(
        id=provider_id,
        name="Test Provider",
        email="f2provider@example.com",
        password_hash="test-hash",
        role=UserRole.PROVIDER,
    )

    category = ServiceCategory(
        id=category_id,
        name="F2 Cleaning",
        default_duration_min=60,
    )

    db_session.add_all([customer, provider_user, category])
    db_session.flush()

    db_session.add(
        Provider(
            user_id=provider_id,
            service_radius_km=10.0,
            base_lat=19.0760,
            base_lng=72.8777,
            max_daily_minutes=480,
        )
    )

    task = Task(
        id=task_id,
        customer_id=customer_id,
        category_id=category_id,
        raw_text="Need cleaning",
        language="en",
        pickup_locality="Mumbai",
        pickup_lat=19.0760,
        pickup_lng=72.8777,
        window_start=datetime(2026, 11, 14, 4, 30, tzinfo=UTC),
        window_end=datetime(2026, 11, 14, 6, 30, tzinfo=UTC),
        duration_min=60,
        status="pending",
    )

    db_session.add(task)
    db_session.flush()

    simulator_provider = SimulatorProvider(
        provider_id=str(provider_id),
        base_location=Location(19.0760, 72.8777),
        service_radius_km=10.0,
        max_daily_minutes=480,
        skills={str(category_id): 3},
        availability=[
            SimulatorAvailability(
                weekday=6,
                start_minute=540,
                end_minute=1020,
            )
        ],
        approved=True,
    )

    instance = SimulationInstance(
        planning_date=date(2026, 11, 14),
        seed=1,
        customers=[],
        providers=[simulator_provider],
        tasks=[],
    )

    visit = VisitTiming(
        task_id=str(task_id),
        start_minute=600,
        finish_minute=660,
        waiting_minutes=0,
    )

    route_result = RouteCheckResult(
        feasible=True,
        visits=(visit,),
        travel_minutes=10,
        service_minutes=60,
        capacity_minutes=480,
    )

    bookings = persist_f2_bookings(
        db_session,
        instance,
        [route_result],
        run_id,
    )

    db_session.commit()

    assert len(bookings) == 1
    assert bookings[0].task_id == task_id
    assert bookings[0].provider_id == provider_id

    saved_task = db_session.get(Task, task_id)
    assert saved_task.status == "matched"

    event = (
        db_session.query(BookingEvent)
        .filter_by(booking_id=bookings[0].id)
        .one()
    )
    assert event.event_type == "created"

def test_persist_f3_bookings(db_session):
    customer_id = uuid4()
    provider_id = uuid4()
    category_id = uuid4()
    task_id = uuid4()
    run_id = uuid4()

    customer = User(
        id=customer_id,
        name="F3 Customer",
        email="f3customer@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
    )

    provider_user = User(
        id=provider_id,
        name="F3 Provider",
        email="f3provider@example.com",
        password_hash="test-hash",
        role=UserRole.PROVIDER,
    )

    category = ServiceCategory(
        id=category_id,
        name="F3 Cleaning",
        default_duration_min=60,
    )

    db_session.add_all([customer, provider_user, category])
    db_session.flush()

    db_session.add(
        Provider(
            user_id=provider_id,
            service_radius_km=10.0,
            base_lat=19.0760,
            base_lng=72.8777,
            max_daily_minutes=480,
        )
    )

    task = Task(
        id=task_id,
        customer_id=customer_id,
        category_id=category_id,
        raw_text="Need cleaning",
        language="en",
        pickup_locality="Mumbai",
        pickup_lat=19.0760,
        pickup_lng=72.8777,
        window_start=datetime(2026, 11, 14, 4, 30, tzinfo=UTC),
        window_end=datetime(2026, 11, 14, 6, 30, tzinfo=UTC),
        duration_min=60,
        status="pending",
    )

    db_session.add(task)
    db_session.flush()

    explanation = SimpleNamespace(
        task_id=str(task_id),
        provider_id=str(provider_id),
        scheduled_start_minute=600,
        static_fit=0.85,
        inbound_travel_minutes=10,
        service_minutes=60,
    )

    result = SimpleNamespace(explanations=(explanation,))

    bookings = persist_f3_bookings(
        db_session,
        result,
        date(2026, 11, 14),
        run_id,
    )

    db_session.commit()

    assert len(bookings) == 1
    assert bookings[0].task_id == task_id
    assert bookings[0].provider_id == provider_id
    assert bookings[0].match_score == 0.85

    saved_task = db_session.get(Task, task_id)
    assert saved_task.status == "matched"

    event = (
        db_session.query(BookingEvent)
        .filter_by(booking_id=bookings[0].id)
        .one()
    )
    assert event.event_type == "created"