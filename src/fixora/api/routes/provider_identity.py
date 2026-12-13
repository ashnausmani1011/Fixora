
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.identity_document_service import save_identity_document

router = APIRouter(prefix="/providers", tags=["Provider Identity"])


@router.post("/me/identity-document", status_code=status.HTTP_201_CREATED)
async def upload_identity_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    content = await file.read(5 * 1024 * 1024 + 1)
    try:
        item = save_identity_document(
            db, current_user.id, content, file.content_type or ""
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {
        "provider_id": str(item.provider_id),
        "verification_status": item.verification_status,
        "uploaded_at": item.uploaded_at,
        "message": "Document uploaded privately and is awaiting admin review.",
    }
