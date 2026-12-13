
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
    bookings,
    llm_calls,
    provider_availability,
    provider_skills,
    providers,
    service_categories,
    tasks,
    users,
)
from fixora.database.algorithm_runs import AlgorithmRun
from fixora.database.base import Base
from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task as DBTask
from fixora.database.users import User
from fixora.services import matching_service
from fixora.simulator.models import (
    Location,
    ProviderAvailability,
    SimulationInstance,
)
from fixora.simulator.models import (
    Provider as SimulatorProvider,
)
from fixora.simulator.models import (
    Task as SimulatorTask,
)


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    testing_session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    session = testing_session()

    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def create_matching_test_data(db_session):
    customer_id = uuid4()
    provider_id = uuid4()
    category_id = uuid4()
    task_id = uuid4()

    customer = User(
        id=customer_id,
        name="Workflow Customer",
        email="workflow_customer@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
    )

    provider_user = User(
        id=provider_id,
        name="Workflow Provider",
        email="workflow_provider@example.com",
        password_hash="test-hash",
        role=UserRole.PROVIDER,
    )

    category = ServiceCategory(
        id=category_id,
        name="Workflow Cleaning",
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

    db_task = DBTask(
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

    db_session.add(db_task)
    db_session.flush()

    simulator_provider = SimulatorProvider(
        provider_id=str(provider_id),
        base_location=Location(19.0760, 72.8777),
        service_radius_km=10.0,
        max_daily_minutes=480,
        skills={str(category_id): 3},
        availability=[
            ProviderAvailability(
                weekday=6,
                start_minute=540,
                end_minute=1020,
            )
        ],
        approved=True,
    )

    simulator_task = SimulatorTask(
        task_id=str(task_id),
        customer_id=str(customer_id),
        category_id=str(category_id),
        entry_location=Location(19.0760, 72.8777),
        exit_location=Location(19.0760, 72.8777),
        service_minutes=60,
        earliest_start=600,
        deadline=720,
    )

    instance = SimulationInstance(
        planning_date=date(2026, 11, 14),
        seed=1,
        customers=[],
        providers=[simulator_provider],
        tasks=[simulator_task],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )

    return task_id, provider_id, instance


def test_execute_f2_matching(db_session, monkeypatch):
    task_id, provider_id, instance = create_matching_test_data(
        db_session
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

    monkeypatch.setattr(
        matching_service,
        "build_simulation_instance",
        lambda *args, **kwargs: instance,
    )

    monkeypatch.setattr(
        matching_service,
        "evaluate_f2",
        lambda instance: [route_result],
    )

    result = matching_service.execute_matching(
        db=db_session,
        planning_date=date(2026, 11, 14),
        algorithm_name="F2",
    )

    assert result["algorithm_name"] == "F2"
    assert result["booking_count"] == 1
    assert result["metrics"]["assigned_tasks"] == 1

    saved_task = db_session.get(DBTask, task_id)
    assert saved_task.status == "matched"

    booking = db_session.query(Booking).one()
    assert booking.task_id == task_id
    assert booking.provider_id == provider_id
    assert booking.status == "proposed"

    event = db_session.query(BookingEvent).one()
    assert event.event_type == "created"

    run = db_session.query(AlgorithmRun).one()
    assert run.algorithm_name == "F2"
    assert run.feature == "matching"


def test_execute_f3_matching(db_session, monkeypatch):
    task_id, provider_id, instance = create_matching_test_data(
        db_session
    )

    explanation = SimpleNamespace(
        task_id=str(task_id),
        provider_id=str(provider_id),
        scheduled_start_minute=600,
        static_fit=0.85,
        inbound_travel_minutes=10,
        service_minutes=60,
    )

    objective = SimpleNamespace(
        unassigned_tasks=0,
        travel_minutes=10,
        mismatch=0.1,
        workload_imbalance=0.2,
        travel_component=0.1,
        mismatch_component=0.1,
        imbalance_component=0.2,
        j_rest=0.4,
    )

    f3_result = SimpleNamespace(
        explanations=(explanation,),
        unassigned_task_ids=(),
        objective=objective,
        local_search_iterations=5,
    )

    monkeypatch.setattr(
        matching_service,
        "build_simulation_instance",
        lambda *args, **kwargs: instance,
    )

    monkeypatch.setattr(
        matching_service,
        "solve_f3",
        lambda *args, **kwargs: f3_result,
    )

    result = matching_service.execute_matching(
        db=db_session,
        planning_date=date(2026, 11, 14),
        algorithm_name="F3",
    )

    assert result["algorithm_name"] == "F3"
    assert result["booking_count"] == 1
    assert result["metrics"]["assigned_tasks"] == 1

    saved_task = db_session.get(DBTask, task_id)
    assert saved_task.status == "matched"

    booking = db_session.query(Booking).one()
    assert booking.task_id == task_id
    assert booking.provider_id == provider_id
    assert booking.match_score == 0.85

    event = db_session.query(BookingEvent).one()
    assert event.event_type == "created"

    run = db_session.query(AlgorithmRun).one()
    assert run.algorithm_name == "F3"
    assert run.feature == "matching"
