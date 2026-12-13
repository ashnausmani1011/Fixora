
import os
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.device_tokens import DeviceToken


def _firebase_messaging():
    """Return Firebase Messaging when configured; otherwise disable push safely."""
    credential_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
    if not credential_path:
        return None
    path = Path(credential_path).expanduser()
    if not path.is_file():
        return None
    try:
        import firebase_admin
        from firebase_admin import credentials, messaging

        try:
            app = firebase_admin.get_app()
        except ValueError:
            app = firebase_admin.initialize_app(credentials.Certificate(str(path)))
        return messaging, app
    except (ImportError, ValueError, OSError):
        return None


def register_device_token(
    db: Session, user_id, token: str, platform: str
) -> DeviceToken:
    existing = db.scalar(
        select(DeviceToken).where(
            DeviceToken.user_id == user_id, DeviceToken.token == token
        )
    )
    if existing:
        existing.platform = platform
        db.commit()
        db.refresh(existing)
        return existing
    item = DeviceToken(user_id=user_id, token=token, platform=platform)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def unregister_device_token(db: Session, user_id, token: str) -> bool:
    item = db.scalar(
        select(DeviceToken).where(
            DeviceToken.user_id == user_id, DeviceToken.token == token
        )
    )
    if item is None:
        return False
    db.delete(item)
    db.commit()
    return True


def send_user_notification(db: Session, user_id, title: str, body: str) -> int:
    configured = _firebase_messaging()
    if configured is None:
        return 0
    messaging, _app = configured
    tokens = db.scalars(
        select(DeviceToken.token).where(DeviceToken.user_id == user_id)
    ).all()
    sent = 0
    for token in tokens:
        try:
            messaging.send(messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                token=token,
            ))
            sent += 1
        except Exception:
            # A stale token or Firebase outage must not break booking workflows.
            continue
    return sent
