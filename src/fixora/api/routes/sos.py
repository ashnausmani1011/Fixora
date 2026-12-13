from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.sos_alerts import SOSAlert
from fixora.database.users import User
from fixora.realtime import sio

router = APIRouter(prefix="/sos", tags=["SOS Emergency Alerts"])


class SOSCreateRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class SOSStatusRequest(BaseModel):
    status: Literal["acknowledged", "resolved"]


def _serialize(alert: SOSAlert, provider: User, admin: User | None = None) -> dict:
    return {
        "id": str(alert.id), "provider_id": str(alert.provider_id),
        "provider_name": provider.name, "provider_email": provider.email,
        "reason": alert.reason, "latitude": alert.latitude, "longitude": alert.longitude,
        "status": alert.status, "created_at": alert.created_at.isoformat() if alert.created_at else None,
        "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
        "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
        "acknowledged_by": str(alert.acknowledged_by) if alert.acknowledged_by else None,
    }


@router.post("/alerts", status_code=201)
async def create_sos_alert(
    payload: SOSCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    alert = SOSAlert(
        provider_id=current_user.id, reason=payload.reason.strip(),
        latitude=payload.latitude, longitude=payload.longitude, status="open",
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    result = _serialize(alert, current_user)
    await sio.emit("sos:new", result, room="role:admin")
    return result


@router.get("/admin/alerts")
def list_sos_alerts(
    status: Literal["open", "acknowledged", "resolved"] | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    query = db.query(SOSAlert, User).join(User, User.id == SOSAlert.provider_id)
    if status:
        query = query.filter(SOSAlert.status == status)
    rows = query.order_by(SOSAlert.created_at.desc()).limit(limit).all()
    return {"alerts": [_serialize(alert, provider) for alert, provider in rows]}


@router.patch("/admin/alerts/{alert_id}")
async def update_sos_alert(
    alert_id: UUID,
    payload: SOSStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    alert = db.get(SOSAlert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="SOS alert not found.")
    if payload.status == "acknowledged":
        if alert.status == "resolved":
            raise HTTPException(status_code=409, detail="Resolved alerts cannot be acknowledged.")
        alert.status = "acknowledged"
        alert.acknowledged_by = current_user.id
        alert.acknowledged_at = datetime.now(timezone.utc)
    else:
        alert.status = "resolved"
        alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    provider = db.get(User, alert.provider_id)
    result = _serialize(alert, provider)
    # Notify admin dashboards and the provider who raised the alert.
    await sio.emit("sos:updated", result, room="role:admin")
    await sio.emit("sos:updated", result, room=f"user:{alert.provider_id}")
    return result
