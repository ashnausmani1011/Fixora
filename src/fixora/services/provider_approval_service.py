import os
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.enums import ProviderVerificationStatus
from fixora.database.provider_identity_documents import ProviderIdentityDocument
from fixora.database.providers import Provider


def review_provider(
    db: Session,
    provider_id: UUID,
    reviewer_id: UUID,
    decision: ProviderVerificationStatus,
    review_notes: str | None = None,
) -> Provider:
    """Approve or reject a pending provider application."""

    provider = db.scalar(
        select(Provider).where(Provider.user_id == provider_id)
    )

    if provider is None:
        raise ValueError("Provider not found.")

    if provider.verification_status != ProviderVerificationStatus.PENDING:
        raise ValueError("Only pending providers can be reviewed.")

    if decision not in (
        ProviderVerificationStatus.APPROVED,
        ProviderVerificationStatus.REJECTED,
    ):
        raise ValueError("Invalid provider review decision.")

    if decision == ProviderVerificationStatus.APPROVED and os.getenv(
        "REQUIRE_PROVIDER_ID_DOCUMENT", "false"
    ).casefold() == "true":
        document = db.scalar(
            select(ProviderIdentityDocument).where(
                ProviderIdentityDocument.provider_id == provider_id,
                ProviderIdentityDocument.verification_status == "approved",
            )
        )
        if document is None:
            raise ValueError(
                "An admin-approved government ID document is required before provider approval."
            )

    provider.verification_status = decision
    provider.reviewed_by = reviewer_id
    provider.reviewed_at = datetime.now(UTC)
    provider.review_notes = review_notes

    try:
        db.commit()
        db.refresh(provider)
    except Exception:
        db.rollback()
        raise

    return provider