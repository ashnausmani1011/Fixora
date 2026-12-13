
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.service_categories import ServiceCategory
from fixora.services.assistant_category_service import resolve_service_category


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
def active_category(db_session):
    category = ServiceCategory(
        name="Electrician",
        default_duration_min=60,
        active=True,
    )
    db_session.add(category)
    db_session.commit()
    return category


def test_resolves_active_category(db_session, active_category):
    result = resolve_service_category(db_session, "Electrician")

    assert result is not None
    assert result.id == active_category.id


def test_category_matching_is_case_insensitive(db_session, active_category):
    result = resolve_service_category(db_session, "electrician")

    assert result is not None
    assert result.id == active_category.id


def test_rejects_inactive_category(db_session):
    category = ServiceCategory(
        name="Plumbing",
        default_duration_min=45,
        active=False,
    )
    db_session.add(category)
    db_session.commit()

    assert resolve_service_category(db_session, "Plumbing") is None


def test_returns_none_for_unknown_category(db_session):
    assert resolve_service_category(db_session, "Unknown Service") is None


@pytest.mark.parametrize("category_name", [None, "", "   "])
def test_returns_none_for_missing_category_name(db_session, category_name):
    assert resolve_service_category(db_session, category_name) is None
