
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.session import get_db
from fixora.main import app


@pytest.fixture
def client():
    """Create an isolated API test database."""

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

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_api_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_api_customer_registration(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "API Test Customer",
            "email": "api.customer@example.com",
            "password": "Test@12345",
            "role": "customer",
            "preferred_language": "en",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "API Test Customer"
    assert response.json()["role"] == "customer"
    assert "password_hash" not in response.json()


def test_api_duplicate_registration_rejected(client):
    payload = {
        "name": "API Test Customer",
        "email": "api.customer@example.com",
        "password": "Test@12345",
        "role": "customer",
    }

    first_response = client.post("/auth/register", json=payload)
    second_response = client.post("/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 400


def test_api_successful_login(client):
    client.post(
        "/auth/register",
        json={
            "name": "API Test Customer",
            "email": "api.customer@example.com",
            "password": "Test@12345",
            "role": "customer",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "api.customer@example.com",
            "password": "Test@12345",
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_api_invalid_login_rejected(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "WrongPassword",
        },
    )

    assert response.status_code == 401


def test_api_profile_requires_authentication(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_api_profile_with_valid_token(client):
    client.post(
        "/auth/register",
        json={
            "name": "API Test Customer",
            "email": "api.customer@example.com",
            "password": "Test@12345",
            "role": "customer",
        },
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "api.customer@example.com",
            "password": "Test@12345",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "API Test Customer"
    assert response.json()["email"] == "api.customer@example.com"
    assert response.json()["role"] == "customer"


def test_api_profile_rejects_invalid_token(client):
    response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401

def test_admin_endpoint_rejects_customer(client):
    client.post(
        "/auth/register",
        json={
            "name": "Test Customer",
            "email": "customer@example.com",
            "password": "Test@12345",
            "role": "customer",
        },
    )

    login = client.post(
        "/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Test@12345",
        },
    )

    token = login.json()["access_token"]

    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_endpoint_rejects_provider(client):
    client.post(
        "/auth/register",
        json={
            "name": "Test Provider",
            "email": "provider@example.com",
            "password": "Test@12345",
            "role": "provider",
        },
    )

    login = client.post(
        "/auth/login",
        json={
            "email": "provider@example.com",
            "password": "Test@12345",
        },
    )

    token = login.json()["access_token"]

    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_endpoint_requires_authentication(client):
    response = client.get("/admin/dashboard")

    assert response.status_code == 401


def test_admin_endpoint_allows_admin(client):
    from fixora.auth.passwords import hash_password
    from fixora.database.enums import UserRole
    from fixora.database.users import User

    db = next(app.dependency_overrides[get_db]())

    try:
        admin = User(
            name="Test Admin",
            email="admin@example.com",
            password_hash=hash_password("Admin@12345"),
            role=UserRole.ADMIN,
        )

        db.add(admin)
        db.commit()

    finally:
        db.close()

    login = client.post(
        "/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Admin@12345",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert response.json()["message"] == "Admin dashboard statistics retrieved successfully."
