from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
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

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    return TestClient(app), engine


def register_and_login(client, email, role):
    client.post(
        "/auth/register",
        json={
            "name": "Task API User",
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


def create_category():
    db = next(app.dependency_overrides[get_db]())
    try:
        category = ServiceCategory(
            name="Plumbing",
            default_duration_min=60,
            active=True,
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        return category.id
    finally:
        db.close()


def cleanup(client, engine):
    client.close()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_customer_can_create_task():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "task.customer@example.com", "customer"
        )
        category_id = create_category()

        response = client.post(
            "/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "category_id": str(category_id),
                "raw_text": "Need a plumber",
                "language": "en",
                "pickup_locality": "Churchgate",
                "pickup_lat": 18.9322,
                "pickup_lng": 72.8264,
                "window_start": "2026-11-16T10:00:00+05:30",
                "window_end": "2026-11-16T12:00:00+05:30",
                "duration_min": 60,
            },
        )

        assert response.status_code == 201
        assert response.json()["status"] == "pending"
        assert response.json()["is_synthetic"] is False
        assert response.json()["raw_text"] == "Need a plumber"
    finally:
        cleanup(client, engine)


def test_task_creation_requires_authentication():
    client, engine = create_test_client()
    try:
        response = client.post("/tasks", json={})
        assert response.status_code == 401
    finally:
        cleanup(client, engine)


def test_provider_cannot_create_customer_task():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "task.provider@example.com", "provider"
        )

        response = client.post(
            "/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={},
        )

        assert response.status_code == 403
    finally:
        cleanup(client, engine)


def test_task_creation_rejects_unknown_category():
    client, engine = create_test_client()
    try:
        token = register_and_login(
            client, "task.unknown@example.com", "customer"
        )

        response = client.post(
            "/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "category_id": "00000000-0000-0000-0000-000000000001",
                "raw_text": "Need a plumber",
                "language": "en",
                "pickup_locality": "Churchgate",
                "pickup_lat": 18.9322,
                "pickup_lng": 72.8264,
                "window_start": "2026-11-16T10:00:00+05:30",
                "window_end": "2026-11-16T12:00:00+05:30",
                "duration_min": 60,
            },
        )

        assert response.status_code == 400
        assert "not available" in response.json()["detail"]
    finally:
        cleanup(client, engine)
