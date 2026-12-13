
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fixora.api.assistant_schemas import (
    AssistantExtractResponse,
    ExtractedTaskDetails,
)
from fixora.database.base import Base
from fixora.database.enums import PreferredLanguage, UserRole
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.assistant_task_service import create_task_from_assistant


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as db:
        yield db

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def customer(db_session):
    user = User(
        name="Test Customer",
        email="assistant.task@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
        preferred_language=PreferredLanguage.ENGLISH,
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def active_category(db_session):
    category = ServiceCategory(
        name="Electrician",
        default_duration_min=60,
        active=True,
    )
    db_session.add(category)
    db_session.commit()
    return category


def valid_extraction(category_id, duration_min=60):
    return AssistantExtractResponse(
        language="en",
        category_id=category_id,
        extracted_details=ExtractedTaskDetails(
            category_name="Electrician",
            pickup_locality="Churchgate",
            requested_date="2026-11-16",
            window_start_time="10:00",
            window_end_time="12:00",
            duration_min=duration_min,
        ),
        missing_fields=[],
        ready_for_task_creation=True,
    )


def test_creates_task_from_valid_extraction(
    db_session, customer, active_category
):
    extraction = valid_extraction(active_category.id)

    task = create_task_from_assistant(
        db_session,
        customer.id,
        extraction,
        raw_text="I need an electrician in Churchgate.",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
    )

    assert task.id is not None
    assert task.customer_id == customer.id
    assert task.category_id == active_category.id
    assert task.pickup_locality == "Churchgate"
    assert task.raw_text == "I need an electrician in Churchgate."
    assert task.duration_min == 60
    assert task.status == "pending"


def test_uses_category_default_duration_when_duration_missing(
    db_session, customer, active_category
):
    extraction = valid_extraction(active_category.id, duration_min=None)

    task = create_task_from_assistant(
        db_session,
        customer.id,
        extraction,
        raw_text="I need an electrician in Churchgate.",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
    )

    assert task.duration_min == active_category.default_duration_min


def test_uses_explicit_service_duration(
    db_session, customer, active_category
):
    extraction = valid_extraction(active_category.id, duration_min=45)

    task = create_task_from_assistant(
        db_session,
        customer.id,
        extraction,
        raw_text="Repair should take 45 minutes.",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
    )

    assert task.duration_min == 45


def test_rejects_missing_pickup_coordinates(
    db_session, customer, active_category
):
    extraction = valid_extraction(active_category.id)

    with pytest.raises(ValueError, match="coordinates"):
        create_task_from_assistant(
            db_session,
            customer.id,
            extraction,
            raw_text="I need an electrician.",
        )

    assert db_session.query(Task).count() == 0


def test_rejects_incomplete_extraction(db_session, customer, active_category):
    extraction = AssistantExtractResponse(
        language="en",
        category_id=active_category.id,
        extracted_details=ExtractedTaskDetails(
            category_name="Electrician",
        ),
        missing_fields=["pickup_locality", "requested_date"],
        ready_for_task_creation=False,
    )

    with pytest.raises(ValueError, match="incomplete"):
        create_task_from_assistant(
            db_session,
            customer.id,
            extraction,
            raw_text="I need an electrician.",
            pickup_lat=18.9322,
            pickup_lng=72.8264,
        )


def test_rejects_missing_category_id(db_session, customer):
    extraction = valid_extraction(None)

    with pytest.raises(ValueError, match="category"):
        create_task_from_assistant(
            db_session,
            customer.id,
            extraction,
            raw_text="I need an electrician.",
            pickup_lat=18.9322,
            pickup_lng=72.8264,
        )


def test_rejects_invalid_task_time(db_session, customer, active_category):
    extraction = valid_extraction(active_category.id)
    extraction.extracted_details.window_end_time = "09:00"

    with pytest.raises(ValueError, match="after"):
        create_task_from_assistant(
            db_session,
            customer.id,
            extraction,
            raw_text="I need an electrician.",
            pickup_lat=18.9322,
            pickup_lng=72.8264,
        )

    assert db_session.query(Task).count() == 0

def test_rejects_inactive_category(db_session, customer):
    inactive_category = ServiceCategory(
        name="Electrician",
        default_duration_min=60,
        active=False,
    )
    db_session.add(inactive_category)
    db_session.commit()

    extraction = valid_extraction(inactive_category.id)

    with pytest.raises(ValueError, match="unavailable"):
        create_task_from_assistant(
            db_session,
            customer.id,
            extraction,
            raw_text="I need an electrician.",
            pickup_lat=18.9322,
            pickup_lng=72.8264,
        )

    assert db_session.query(Task).count() == 0

def test_commit_false_flushes_without_committing(
    db_session, customer, active_category, monkeypatch
):
    extraction = valid_extraction(active_category.id)
    commit_called = False
    original_commit = db_session.commit

    def track_commit():
        nonlocal commit_called
        commit_called = True
        original_commit()

    monkeypatch.setattr(db_session, "commit", track_commit)

    task = create_task_from_assistant(
        db_session,
        customer.id,
        extraction,
        raw_text="I need an electrician.",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
        commit=False,
    )

    assert task.id is not None
    assert db_session.query(Task).count() == 1
    assert commit_called is False
    assert db_session.in_transaction()