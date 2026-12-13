import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.auth.passwords import hash_password
from fixora.database.base import Base
from fixora.database.enums import (
    ProviderVerificationStatus,
    UserRole,
)
from fixora.database.providers import Provider
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.main import app


@pytest.fixture
def setup_api():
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

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestingSessionLocal() as db:
        admin = User(
            name="Test Admin",
            email="admin@example.com",
            password_hash=hash_password("Admin@12345"),
            role=UserRole.ADMIN,
        )
        provider_user = User(
            name="Test Provider",
            email="provider@example.com",
            password_hash=hash_password("Provider@12345"),
            role=UserRole.PROVIDER,
        )
        customer = User(
            name="Test Customer",
            email="customer@example.com",
            password_hash=hash_password("Customer@12345"),
            role=UserRole.CUSTOMER,
        )

        db.add_all([admin, provider_user, customer])
        db.flush()

        provider = Provider(
            user_id=provider_user.id,
            service_radius_km=10.0,
            base_lat=19.076,
            base_lng=72.8777,
            max_daily_minutes=480,
            verification_status=ProviderVerificationStatus.PENDING,
        )

        db.add(provider)
        db.commit()

        admin_id = admin.id
        provider_id = provider_user.id

    with TestClient(app) as client:
        yield client, admin_id, provider_id

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def get_token(client, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_can_approve_provider(setup_api):
    client, admin_id, provider_id = setup_api

    token = get_token(client, "admin@example.com", "Admin@12345")

    response = client.post(
        f"/admin/providers/{provider_id}/review",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "decision": "approved",
            "review_notes": "Documents verified.",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["verification_status"] == "approved"
    assert data["reviewed_by"] == str(admin_id)
    assert data["review_notes"] == "Documents verified."
    assert data["reviewed_at"] is not None


def test_admin_can_reject_provider(setup_api):
    client, _, provider_id = setup_api

    token = get_token(client, "admin@example.com", "Admin@12345")

    response = client.post(
        f"/admin/providers/{provider_id}/review",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "decision": "rejected",
            "review_notes": "Incomplete documents.",
        },
    )

    assert response.status_code == 200
    assert response.json()["verification_status"] == "rejected"


def test_non_admin_cannot_review_provider(setup_api):
    client, _, provider_id = setup_api

    token = get_token(
        client,
        "customer@example.com",
        "Customer@12345",
    )

    response = client.post(
        f"/admin/providers/{provider_id}/review",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 403


def test_reviewing_provider_twice_is_rejected(setup_api):
    client, _, provider_id = setup_api

    token = get_token(client, "admin@example.com", "Admin@12345")
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/admin/providers/{provider_id}/review"

    first_response = client.post(
        url,
        headers=headers,
        json={"decision": "approved"},
    )
    second_response = client.post(
        url,
        headers=headers,
        json={"decision": "rejected"},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 409


def test_reviewing_nonexistent_provider_returns_404(setup_api):
    from uuid import uuid4

    client, _, _ = setup_api

    token = get_token(client, "admin@example.com", "Admin@12345")

    response = client.post(
        f"/admin/providers/{uuid4()}/review",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 404