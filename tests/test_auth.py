
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.auth.service import authenticate_user, register_user
from fixora.database.base import Base
from fixora.database.enums import PreferredLanguage, UserRole
from fixora.database.providers import Provider


@pytest.fixture
def db_session():
    """Create an isolated in-memory database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with TestingSessionLocal() as session:
        yield session

    Base.metadata.drop_all(engine)
    engine.dispose()


def test_register_customer(db_session):
    user = register_user(
        db_session,
        name="Test Customer",
        email="CUSTOMER@EXAMPLE.COM",
        password="Test@12345",
        role=UserRole.CUSTOMER,
    )

    assert user.email == "customer@example.com"
    assert user.role == UserRole.CUSTOMER
    assert user.password_hash != "Test@12345"


def test_duplicate_email_rejected(db_session):
    register_user(
        db_session,
        name="First User",
        email="test@example.com",
        password="Test@12345",
        role=UserRole.CUSTOMER,
    )

    with pytest.raises(ValueError, match="already exists"):
        register_user(
            db_session,
            name="Second User",
            email="TEST@example.com",
            password="Test@67890",
            role=UserRole.CUSTOMER,
        )


def test_successful_login(db_session):
    register_user(
        db_session,
        name="Test Customer",
        email="test@example.com",
        password="Test@12345",
        role=UserRole.CUSTOMER,
    )

    user = authenticate_user(
        db_session,
        email="TEST@example.com",
        password="Test@12345",
    )

    assert user is not None
    assert user.email == "test@example.com"


def test_incorrect_password_rejected(db_session):
    register_user(
        db_session,
        name="Test Customer",
        email="test@example.com",
        password="Test@12345",
        role=UserRole.CUSTOMER,
    )

    user = authenticate_user(
        db_session,
        email="test@example.com",
        password="WrongPassword",
    )

    assert user is None


def test_admin_self_registration_requires_setup_code(db_session, monkeypatch):
    monkeypatch.delenv("FIXORA_ADMIN_SETUP_CODE", raising=False)

    with pytest.raises(ValueError, match="Admin setup is disabled"):
        register_user(
            db_session,
            name="Test Admin",
            email="admin@example.com",
            password="Test@12345",
            role=UserRole.ADMIN,
        )
        register_user(
            db_session,
            name="Test Admin",
            email="admin@example.com",
            password="Test@12345",
            role=UserRole.ADMIN,
        )


def test_register_provider(db_session):
    user = register_user(
        db_session,
        name="Test Provider",
        email="provider@example.com",
        password="Test@12345",
        role=UserRole.PROVIDER,
        preferred_language=PreferredLanguage.HINDI,
    )

    assert user.role == UserRole.PROVIDER
    assert user.preferred_language == PreferredLanguage.HINDI
    provider_profile = db_session.get(Provider, user.id)
    assert provider_profile is not None
    assert provider_profile.user_id == user.id

