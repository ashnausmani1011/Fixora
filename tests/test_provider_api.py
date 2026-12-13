from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.session import get_db
from fixora.main import app


def create_test_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    testing_session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with testing_session_local() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    return TestClient(app), engine


def register_and_login(client, email, role):
    client.post(
        "/auth/register",
        json={
            "name": "Provider API User",
            "email": email,
            "password": "Test@12345",
            "role": role,
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "Test@12345",
        },
    )

    return response.json()["access_token"]


def cleanup(client, engine):
    client.close()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_provider_can_create_profile():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "provider1@example.com", "provider"
        )

        response = client.post(
            "/providers/me",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "service_radius_km": 10,
                "base_lat": 18.9322,
                "base_lng": 72.8264,
                "max_daily_minutes": 480,
            },
        )

        assert response.status_code == 200
        assert response.json()["verification_status"] == "pending"
        assert response.json()["service_radius_km"] == 10
    finally:
        cleanup(client, engine)


def test_provider_profile_upsert_updates_existing():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "provider2@example.com", "provider"
        )
        headers = {"Authorization": f"Bearer {token}"}
        payload = {
            "service_radius_km": 10,
            "base_lat": 18.9322,
            "base_lng": 72.8264,
            "max_daily_minutes": 480,
        }

        first_response = client.post(
            "/providers/me", headers=headers, json=payload
        )
        second_response = client.post(
            "/providers/me", headers=headers, json=payload
        )

        assert first_response.status_code == 200
        assert second_response.status_code == 200
        assert first_response.json()["service_radius_km"] == 10
        assert second_response.json()["service_radius_km"] == 10
    finally:
        cleanup(client, engine)


def test_provider_profile_requires_authentication():
    client, engine = create_test_client()
    try:
        response = client.post(
            "/providers/me",
            json={
                "service_radius_km": 10,
                "base_lat": 18.9322,
                "base_lng": 72.8264,
                "max_daily_minutes": 480,
            },
        )

        assert response.status_code == 401
    finally:
        cleanup(client, engine)


def test_customer_cannot_create_provider_profile():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "customer1@example.com", "customer"
        )

        response = client.post(
            "/providers/me",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "service_radius_km": 10,
                "base_lat": 18.9322,
                "base_lng": 72.8264,
                "max_daily_minutes": 480,
            },
        )

        assert response.status_code == 403
    finally:
        cleanup(client, engine)
