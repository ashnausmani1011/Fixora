
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.auth.passwords import hash_password
from fixora.database.base import Base
from fixora.database.bookings import Booking
from fixora.database.enums import ProviderVerificationStatus, UserRole
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.tasks import Task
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
        provider_user = User(
            name="Test Provider",
            email="provider@example.com",
            password_hash=hash_password("Provider@12345"),
            role=UserRole.PROVIDER,
        )
        other_provider = User(
            name="Other Provider",
            email="other@example.com",
            password_hash=hash_password("Other@12345"),
            role=UserRole.PROVIDER,
        )
        customer = User(
            name="Test Customer",
            email="customer@example.com",
            password_hash=hash_password("Customer@12345"),
            role=UserRole.CUSTOMER,
        )

        db.add_all([provider_user, other_provider, customer])
        db.flush()

        provider = Provider(
            user_id=provider_user.id,
            service_radius_km=10.0,
            base_lat=19.076,
            base_lng=72.8777,
            max_daily_minutes=480,
            verification_status=ProviderVerificationStatus.APPROVED,
        )

        other_provider_record = Provider(
            user_id=other_provider.id,
            service_radius_km=10.0,
            base_lat=19.076,
            base_lng=72.8777,
            max_daily_minutes=480,
        )

        category = ServiceCategory(
            name="Cleaning",
            default_duration_min=60,
        )

        db.add_all([provider, other_provider_record, category])
        db.flush()

        task = Task(
            customer_id=customer.id,
            category_id=category.id,
            raw_text="Need home cleaning",
            language="en",
            pickup_locality="Mumbai",
            pickup_lat=19.076,
            pickup_lng=72.8777,
            window_start=datetime.now(UTC) + timedelta(days=1),
            window_end=datetime.now(UTC) + timedelta(days=1, hours=2),
            duration_min=60,
            status="matched",
        )

        db.add(task)
        db.flush()

        booking = Booking(
            task_id=task.id,
            provider_id=provider_user.id,
            scheduled_start=datetime.now(UTC) + timedelta(days=1),
            scheduled_end=datetime.now(UTC) + timedelta(days=1, hours=1),
            status="proposed",
            match_score=0.85,
            explanation={},
        )

        db.add(booking)
        db.commit()

        provider_id = provider_user.id
        customer_id = customer.id
        booking_id = booking.id

    with TestClient(app) as client:
        yield client, provider_id, customer_id, booking_id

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


# Booking Accept/Decline Tests


def test_provider_can_accept_booking(setup_api):
    client, provider_id, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.post(
        f"/bookings/{booking_id}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "accepted"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    assert response.json()["provider_id"] == str(provider_id)


def test_provider_can_decline_booking(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.post(
        f"/bookings/{booking_id}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "declined"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "declined"


def test_pending_provider_cannot_accept_booking(setup_api):
    client, provider_id, _, booking_id = setup_api

    # Change the provider status to PENDING for this security test.
    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        provider = db.get(Provider, provider_id)
        assert provider is not None

        provider.verification_status = ProviderVerificationStatus.PENDING
        db.commit()
    finally:
        db_generator.close()

    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.post(
        f"/bookings/{booking_id}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "accepted"},
    )

    assert response.status_code == 403
    assert "identity must be approved" in response.json()["detail"].lower()


def test_other_provider_cannot_respond_to_booking(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "other@example.com", "Other@12345")

    response = client.post(
        f"/bookings/{booking_id}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "accepted"},
    )

    assert response.status_code == 403


def test_customer_cannot_respond_to_booking(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "customer@example.com", "Customer@12345")

    response = client.post(
        f"/bookings/{booking_id}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "accepted"},
    )

    assert response.status_code == 403


def test_booking_cannot_be_responded_to_twice(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")
    headers = {"Authorization": f"Bearer {token}"}
    url = f"/bookings/{booking_id}/respond"

    first = client.post(
        url,
        headers=headers,
        json={"decision": "accepted"},
    )
    second = client.post(
        url,
        headers=headers,
        json={"decision": "declined"},
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_nonexistent_booking_returns_404(setup_api):
    client, _, _, _ = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.post(
        f"/bookings/{uuid4()}/respond",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "accepted"},
    )

    assert response.status_code == 404


def test_booking_response_requires_authentication(setup_api):
    client, _, _, booking_id = setup_api

    response = client.post(
        f"/bookings/{booking_id}/respond",
        json={"decision": "accepted"},
    )

    assert response.status_code == 401


# Booking Status Tracking Tests


def test_provider_can_view_booking_status(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.get(
        f"/bookings/{booking_id}/status",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "proposed"
    assert response.json()["events"] == []


def test_customer_can_view_booking_status(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "customer@example.com", "Customer@12345")

    response = client.get(
        f"/bookings/{booking_id}/status",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "proposed"


def test_other_provider_cannot_view_booking_status(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "other@example.com", "Other@12345")

    response = client.get(
        f"/bookings/{booking_id}/status",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_booking_status_includes_event_history(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")
    headers = {"Authorization": f"Bearer {token}"}

    accept_response = client.post(
        f"/bookings/{booking_id}/respond",
        headers=headers,
        json={"decision": "accepted"},
    )

    assert accept_response.status_code == 200

    response = client.get(
        f"/bookings/{booking_id}/status",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    assert len(response.json()["events"]) == 1
    assert response.json()["events"][0]["event_type"] == "accepted"


def test_nonexistent_booking_status_returns_404(setup_api):
    client, _, _, _ = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.get(
        f"/bookings/{uuid4()}/status",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_booking_status_requires_authentication(setup_api):
    client, _, _, booking_id = setup_api

    response = client.get(f"/bookings/{booking_id}/status")

    assert response.status_code == 401


# Booking Lifecycle Tests

def test_provider_can_update_booking_to_arrived(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")
    headers = {"Authorization": f"Bearer {token}"}

    accepted = client.post(
        f"/bookings/{booking_id}/respond",
        headers=headers,
        json={"decision": "accepted"},
    )
    assert accepted.status_code == 200

    on_the_way = client.post(
        f"/bookings/{booking_id}/lifecycle",
        headers=headers,
        json={"status": "on_the_way"},
    )
    assert on_the_way.status_code == 200
    assert on_the_way.json()["status"] == "on_the_way"

    arrived = client.post(
        f"/bookings/{booking_id}/lifecycle",
        headers=headers,
        json={"status": "arrived"},
    )
    assert arrived.status_code == 200
    assert arrived.json()["status"] == "arrived"


def test_provider_cannot_skip_lifecycle_status(setup_api):
    client, _, _, booking_id = setup_api
    token = get_token(client, "provider@example.com", "Provider@12345")

    response = client.post(
        f"/bookings/{booking_id}/lifecycle",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "arrived"},
    )

    assert response.status_code == 409
