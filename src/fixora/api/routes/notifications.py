
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from fixora.auth.dependencies import get_current_user
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.firebase_notification_service import (
    register_device_token,
    unregister_device_token,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class DeviceTokenRequest(BaseModel):
    token: str = Field(min_length=20, max_length=4096)
    platform: Literal["android", "ios", "web", "unknown"] = "unknown"


@router.post("/devices", status_code=201)
def add_device(
    request: DeviceTokenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = register_device_token(db, current_user.id, request.token, request.platform)
    return {"registered": True, "device_id": str(item.id)}


@router.delete("/devices")
def remove_device(
    request: DeviceTokenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return {
        "removed": unregister_device_token(db, current_user.id, request.token)
    }
