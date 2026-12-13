import os
from uuid import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fixora.api.schemas import ProviderCreateRequest
from fixora.database.providers import Provider



def get_or_create_provider_profile(db: Session, provider_id: UUID) -> Provider:
    """Return a provider profile, safely handling concurrent creation."""
    provider = db.get(Provider, provider_id)
    if provider is not None:
        return provider

    provider = Provider(
        user_id=provider_id,
        service_radius_km=25.0,
        base_lat=float(os.getenv("FIXORA_DEFAULT_PROVIDER_LAT", "19.0760")),
        base_lng=float(os.getenv("FIXORA_DEFAULT_PROVIDER_LNG", "72.8777")),
        max_daily_minutes=480,
    )

    try:
        db.add(provider)
        db.commit()
        db.refresh(provider)
        return provider
    except IntegrityError:
        db.rollback()
        existing_provider = db.get(Provider, provider_id)
        if existing_provider is not None:
            return existing_provider
        raise
    except Exception:
        db.rollback()
        raise


def create_provider_profile(
    db: Session,
    provider_id: UUID,
    request: ProviderCreateRequest,
) -> tuple[Provider, bool]:
    """Create or update the caller's provider profile safely."""
    provider = db.get(Provider, provider_id)
    created = provider is None

    if created:
        provider = Provider(user_id=provider_id)
        db.add(provider)

    provider.service_radius_km = request.service_radius_km
    provider.base_lat = request.base_lat
    provider.base_lng = request.base_lng
    provider.max_daily_minutes = request.max_daily_minutes

    try:
        db.commit()
        db.refresh(provider)
    except IntegrityError:
        db.rollback()
        provider = db.get(Provider, provider_id)
        if provider is None:
            raise

        provider.service_radius_km = request.service_radius_km
        provider.base_lat = request.base_lat
        provider.base_lng = request.base_lng
        provider.max_daily_minutes = request.max_daily_minutes
        db.commit()
        db.refresh(provider)
        created = False
    except Exception:
        db.rollback()
        raise

    return provider, created
