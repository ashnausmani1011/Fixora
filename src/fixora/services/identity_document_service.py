
import hashlib
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.provider_identity_documents import ProviderIdentityDocument
from fixora.services.provider_service import get_or_create_provider_profile

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024
ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


def private_document_root() -> Path:
    configured = os.getenv("FIXORA_PRIVATE_UPLOAD_DIR")
    if configured:
        root = Path(configured).expanduser().resolve()
    else:
        root = Path(__file__).resolve().parents[3] / "var" / "private" / "provider_ids"
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_identity_document(
    db: Session, provider_id: uuid.UUID, content: bytes, content_type: str
) -> ProviderIdentityDocument:
    get_or_create_provider_profile(db, provider_id)
    if content_type not in ALLOWED_TYPES:
        raise ValueError("Upload a PDF, JPEG or PNG identity document.")
    if not content or len(content) > MAX_DOCUMENT_BYTES:
        raise ValueError("Identity document must be between 1 byte and 5 MB.")

    # Basic signature validation prevents a renamed arbitrary file from being accepted.
    valid_signature = (
        content_type == "application/pdf" and content.startswith(b"%PDF-")
    ) or (
        content_type == "image/jpeg" and content.startswith(b"\xff\xd8\xff")
    ) or (
        content_type == "image/png"
        and content.startswith(b"\x89PNG\r\n\x1a\n")
    )
    if not valid_signature:
        raise ValueError("The uploaded file content does not match its file type.")

    root = private_document_root()
    filename = f"{uuid.uuid4().hex}{ALLOWED_TYPES[content_type]}"
    destination = root / filename
    destination.write_bytes(content)

    existing = db.scalar(
        select(ProviderIdentityDocument).where(
            ProviderIdentityDocument.provider_id == provider_id
        )
    )
    if existing:
        old_path = root / existing.storage_key
        existing.storage_key = filename
        existing.content_type = content_type
        existing.sha256 = hashlib.sha256(content).hexdigest()
        existing.verification_status = "pending"
        existing.reviewed_by = None
        existing.reviewed_at = None
        existing.review_notes = None
        try:
            db.commit()
            if old_path.exists() and old_path != destination:
                old_path.unlink()
            db.refresh(existing)
        except Exception:
            db.rollback()
            destination.unlink(missing_ok=True)
            raise
        return existing

    document = ProviderIdentityDocument(
        provider_id=provider_id,
        storage_key=filename,
        content_type=content_type,
        sha256=hashlib.sha256(content).hexdigest(),
        verification_status="pending",
    )
    try:
        db.add(document)
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise
    return document


def get_identity_document(db: Session, provider_id: uuid.UUID):
    document = db.scalar(
        select(ProviderIdentityDocument).where(
            ProviderIdentityDocument.provider_id == provider_id
        )
    )
    if document is None:
        raise LookupError("Identity document not found.")
    path = private_document_root() / document.storage_key
    if not path.is_file():
        raise LookupError("Stored identity document is unavailable.")
    return document, path


def review_identity_document(
    db: Session,
    provider_id: uuid.UUID,
    reviewer_id: uuid.UUID,
    decision: str,
    notes: str | None,
) -> ProviderIdentityDocument:
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")
    document = db.scalar(
        select(ProviderIdentityDocument).where(
            ProviderIdentityDocument.provider_id == provider_id
        )
    )
    if document is None:
        raise LookupError("Identity document not found.")
    if document.verification_status != "pending":
        raise ValueError("Only pending identity documents can be reviewed.")
    document.verification_status = decision
    document.reviewed_by = reviewer_id
    document.reviewed_at = datetime.now(UTC)
    document.review_notes = notes
    try:
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        raise
    return document


