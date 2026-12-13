from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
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

    return TestClient(app), engine, testing_session_local


def register_and_login(client, email, role):
    client.post(
        "/auth/register",
        json={
            "name": "Skill API User",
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
        db.add(
            Provider(
                user_id=provider_id,
                service_radius_km=10,
                base_lat=18.9322,
                base_lng=72.8264,
                max_daily_minutes=480,
            )
        )
        db.commit()


def create_category(session_factory, active=True):
    with session_factory() as db:
        category = ServiceCategory(
            name="Plumbing",
            default_duration_min=60,
            active=active,
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        return category.id


def get_user_id(session_factory, email):
    from sqlalchemy import select

    from fixora.database.users import User

    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == email))
        return user.id


def cleanup(client, engine):
    client.close()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_provider_can_add_skill():
    client, engine, session_factory = create_test_client()
    try:
        email = "skill.provider1@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)
        category_id = create_category(session_factory)

        response = client.post(
            "/provider-skills",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "category_id": str(category_id),
                "experience_level": 2,
            },
        )

        assert response.status_code == 201
        assert response.json()["experience_level"] == 2
    finally:
        cleanup(client, engine)


def test_provider_cannot_add_duplicate_skill():
    client, engine, session_factory = create_test_client()
    try:
        email = "skill.provider2@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)
        category_id = create_category(session_factory)

        headers = {"Authorization": f"Bearer {token}"}
        payload = {
            "category_id": str(category_id),
            "experience_level": 1,
        }

        first = client.post(
            "/provider-skills", headers=headers, json=payload
        )
        second = client.post(
            "/provider-skills", headers=headers, json=payload
        )

        assert first.status_code == 201
        assert second.status_code == 201
    finally:
        cleanup(client, engine)


def test_provider_cannot_add_inactive_category():
    client, engine, session_factory = create_test_client()
    try:
        email = "skill.provider3@example.com"
        token = register_and_login(client, email, "provider")
        provider_id = get_user_id(session_factory, email)
        category_id = create_category(session_factory, active=False)

        response = client.post(
            "/provider-skills",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "category_id": str(category_id),
                "experience_level": 1,
            },
        )

        assert response.status_code == 400
    finally:
        cleanup(client, engine)


def test_customer_cannot_add_provider_skill():
    client, engine, _ = create_test_client()
    try:
        token = register_and_login(
            client, "skill.customer@example.com", "customer"
        )

        response = client.post(
            "/provider-skills",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "category_id": "00000000-0000-0000-0000-000000000001",
                "experience_level": 1,
            },
        )

        assert response.status_code == 403
    finally:
        cleanup(client, engine)

