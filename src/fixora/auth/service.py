
import hmac
import os
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fixora.auth.passwords import hash_password, verify_password
from fixora.database.enums import PreferredLanguage, UserRole
from fixora.database.providers import Provider
from fixora.database.users import User


def _normalise_email(email: str) -> str:
    return email.strip().lower()


def _default_provider_location() -> tuple[float, float]:
    latitude = float(os.getenv("FIXORA_DEFAULT_PROVIDER_LAT", "19.0760"))
    longitude = float(os.getenv("FIXORA_DEFAULT_PROVIDER_LNG", "72.8777"))

    if not (-90 <= latitude <= 90):
        raise ValueError("Invalid default provider latitude.")

    if not (-180 <= longitude <= 180):
        raise ValueError("Invalid default provider longitude.")

    return latitude, longitude


def ensure_provider_profile(db: Session, user_id: UUID) -> Provider:
    """
    Ensure that a provider account always has a provider profile.

    Does not commit independently, so it can be used inside a larger
    registration transaction.
    """
    user = db.get(User, user_id)

    if user is None:
        raise ValueError("User account does not exist.")

    if user.role != UserRole.PROVIDER:
        raise ValueError("Only provider accounts can have provider profiles.")

    provider = db.get(Provider, user_id)

    if provider is not None:
        return provider

    latitude, longitude = _default_provider_location()

    provider = Provider(
        user_id=user_id,
        service_radius_km=25.0,
        base_lat=latitude,
        base_lng=longitude,
        max_daily_minutes=480,
    )

    db.add(provider)
    db.flush()

    return provider


def register_user(
    db: Session,
    name: str,
    email: str,
    password: str,
    role: UserRole,
    preferred_language: PreferredLanguage = PreferredLanguage.ENGLISH,
    admin_setup_code: str | None = None,
) -> User:
    """Register a customer/provider or perform protected admin setup."""

    if not name or not name.strip():
        raise ValueError("Name is required.")

    if not email or not email.strip():
        raise ValueError("Email is required.")

    if not password or len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    normalized_email = _normalise_email(email)

    if "@" not in normalized_email:
        raise ValueError("Enter a valid email address.")

    if not isinstance(role, UserRole):
        try:
            role = UserRole(role)
        except (ValueError, TypeError):
            raise ValueError("Invalid account role.")

    if role == UserRole.ADMIN:
        expected_setup_code = os.getenv("FIXORA_ADMIN_SETUP_CODE", "")

        if not expected_setup_code:
            raise ValueError(
                "Admin setup is disabled. Configure "
                "FIXORA_ADMIN_SETUP_CODE in the backend environment."
            )

        if not admin_setup_code or not hmac.compare_digest(
            expected_setup_code,
            admin_setup_code,
        ):
            raise ValueError("The admin setup code is incorrect.")

        existing_admin = db.scalar(
            select(User.id).where(User.role == UserRole.ADMIN)
        )

        if existing_admin:
            raise ValueError(
                "The first admin account already exists. Sign in instead."
            )

    elif role not in (UserRole.CUSTOMER, UserRole.PROVIDER):
        raise ValueError("This account role cannot self-register.")

    existing_user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user:
        raise ValueError("An account with this email already exists.")

    user = User(
        name=name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role=role,
        preferred_language=preferred_language,
    )

    try:
        db.add(user)
        db.flush()

        if role == UserRole.PROVIDER:
            ensure_provider_profile(db, user.id)

        db.commit()
        db.refresh(user)

        return user

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "An account with this email already exists or the account "
            "could not be created."
        ) from exc

    except Exception:
        db.rollback()
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """Authenticate a user using their email and Argon2 password hash."""

    if not email or not password:
        return None

    normalized_email = _normalise_email(email)

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if user is None:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user


def get_user_by_id(db: Session, user_id: UUID) -> User | None:
    """Fetch a user by their UUID."""

    return db.get(User, user_id)
