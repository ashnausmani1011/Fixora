from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fixora.api.schemas import TaskCreateRequest
from fixora.database.base import Base
from fixora.database.enums import PreferredLanguage, UserRole
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.task_service import create_task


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
        email="task.customer@example.com",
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
        name="Plumbing",
        default_duration_min=60,
        active=True,
    )
    db_session.add(category)
    db_session.commit()
    return category


def make_task_request(category_id):
    return TaskCreateRequest(
        category_id=category_id,
        raw_text="Need a plumber",
        language="en",
        pickup_locality="Churchgate",
        pickup_lat=18.9322,
        pickup_lng=72.8264,
        window_start=datetime.fromisoformat("2026-11-16T10:00:00+05:30"),
        window_end=datetime.fromisoformat("2026-11-16T12:00:00+05:30"),
        duration_min=60,
    )


def test_create_task_for_active_category(db_session, customer, active_category):
    request = make_task_request(active_category.id)

    task = create_task(db_session, customer.id, request)

    assert task.id is not None
    assert task.customer_id == customer.id
    assert task.category_id == active_category.id
    assert task.status == "pending"
    assert task.is_synthetic is False


def test_create_task_rejects_inactive_category(db_session, customer):
    category = ServiceCategory(
        name="Inactive Service",
        default_duration_min=45,
        active=False,
    )
    db_session.add(category)
    db_session.commit()

    request = make_task_request(category.id)

    with pytest.raises(ValueError, match="not available"):
        create_task(db_session, customer.id, request)

    assert db_session.query(Task).count() == 0


def test_create_task_rejects_unknown_category(db_session, customer):
    request = make_task_request(uuid4())

    with pytest.raises(ValueError, match="not available"):
        create_task(db_session, customer.id, request)

    assert db_session.query(Task).count() == 0
