
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.provider_availability import ProviderAvailability
from fixora.database.providers import Provider
from fixora.database.session import get_db
from fixora.database.users import User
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

    return TestClient(app), engine, testing_session_local


def register_and_login(client, email, role):
    client.post(
        "/auth/register",
        json={
            "name": "Availability API User",
            "email": email,
            "password": "Test@12345",
            "role": role,
        },
    )

    response = client.post(
        "/auth/login",
        json={"email": email, "password": "Test@12345"},
    )

    return response.json()["access_token"]


def create_provider_profile(session_factory, provider_id):
    with session_factory() as db:
        provider = db.get(Provider, provider_id)
        provider.service_radius_km = 10
        provider.base_lat = 18.9322
        provider.base_lng = 72.8264
        provider.max_daily_minutes = 480
        db.commit()


def get_user_id(session_factory, email):
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == email))
        return user.id


def cleanup(client, engine):
    client.close()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_provider_can_set_availability():
    client, engine, session_factory = create_test_client()
    try:
        email = "availability.provider1@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)

        response = client.put(
            "/providers/me/availability",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "weekday": 1,
                "start_time": "09:00:00",
                "end_time": "17:00:00",
            },
        )

        assert response.status_code == 200
        assert response.json()["weekday"] == 1
        assert response.json()["start_time"] == "09:00:00"
        assert response.json()["end_time"] == "17:00:00"

        with session_factory() as db:
            saved_record = db.scalar(
                select(ProviderAvailability).where(
                    ProviderAvailability.provider_id == provider_id,
                    ProviderAvailability.weekday == 1,
                )
            )
            assert saved_record is not None
            assert saved_record.start_time.strftime("%H:%M:%S") == "09:00:00"
            assert saved_record.end_time.strftime("%H:%M:%S") == "17:00:00"

        refreshed_response = client.get(
            "/providers/me/availability",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert refreshed_response.status_code == 200
        assert len(refreshed_response.json()) == 1
        assert refreshed_response.json()[0]["weekday"] == 1
    finally:
        cleanup(client, engine)

def test_provider_can_update_existing_availability():
    client, engine, session_factory = create_test_client()
    try:
        email = "availability.provider2@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)
        create_provider_profile(session_factory, provider_id)

        headers = {"Authorization": f"Bearer {token}"}

        first_response = client.put(
            "/providers/me/availability",
            headers=headers,
            json={
                "weekday": 2,
                "start_time": "09:00:00",
                "end_time": "17:00:00",
            },
        )

        second_response = client.put(
            "/providers/me/availability",
            headers=headers,
            json={
                "weekday": 2,
                "start_time": "10:00:00",
                "end_time": "18:00:00",
            },
        )

        assert first_response.status_code == 200
        assert second_response.status_code == 200
        assert second_response.json()["start_time"] == "10:00:00"
        assert second_response.json()["end_time"] == "18:00:00"

        with session_factory() as db:
            records = db.scalars(
                select(ProviderAvailability).where(
                    ProviderAvailability.provider_id == provider_id
                )
            ).all()

            assert len(records) == 1
    finally:
        cleanup(client, engine)


def test_provider_cannot_set_invalid_time_range():
    client, engine, session_factory = create_test_client()
    try:
        email = "availability.provider3@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)
        create_provider_profile(session_factory, provider_id)

        response = client.put(
            "/providers/me/availability",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "weekday": 3,
                "start_time": "18:00:00",
                "end_time": "09:00:00",
            },
        )

        assert response.status_code == 400
    finally:
        cleanup(client, engine)


def test_customer_cannot_set_provider_availability():
    client, engine, _ = create_test_client()
    try:
        token = register_and_login(
            client, "availability.customer@example.com", "customer"
        )

        response = client.put(
            "/providers/me/availability",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "weekday": 1,
                "start_time": "09:00:00",
                "end_time": "17:00:00",
            },
        )

        assert response.status_code == 403
    finally:
        cleanup(client, engine)

