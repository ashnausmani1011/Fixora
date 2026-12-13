import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from fixora.api.routes.admin import router as admin_router
from fixora.api.routes.assistant import router as assistant_router
from fixora.api.routes.auth import router as auth_router
from fixora.api.routes.booking_lifecycle import router as booking_lifecycle_router
from fixora.api.routes.bookings import router as bookings_router
from fixora.api.routes.booking_chat import router as booking_chat_router
from fixora.api.routes.matching import router as matching_router
from fixora.api.routes.notifications import router as notifications_router
from fixora.api.routes.photo_diagnosis import router as photo_diagnosis_router
from fixora.api.routes.pricing import router as pricing_router
from fixora.api.routes.provider_availability import (
    router as provider_availability_router,
)
from fixora.api.routes.provider_identity import router as provider_identity_router
from fixora.api.routes.provider_skills import (
    router as provider_skills_router,
)
from fixora.api.routes.providers import router as providers_router
from fixora.api.routes.tasks import router as tasks_router
from fixora.api.routes.sos import router as sos_router
from fixora.api.routes.tracking import router as tracking_router
from fixora.api.routes.users import router as users_router
from fixora.database.session import SessionLocal
from fixora.services.category_seed_service import seed_service_categories
from fixora.services.dispatch_service import expire_stale_offers

logger = logging.getLogger("fixora.startup")


_offer_expiry_task: asyncio.Task | None = None


async def _offer_expiry_worker() -> None:
    """Check offer deadlines continuously so reassignment does not depend on page refresh."""
    while True:
        db = SessionLocal()
        try:
            expire_stale_offers(db)
        except Exception:
            db.rollback()
            logger.exception("Automatic provider offer expiry check failed.")
        finally:
            db.close()
        await asyncio.sleep(15)



@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage Fixora startup tasks and graceful shutdown."""
    global _offer_expiry_task

    db = SessionLocal()
    try:
        seed_service_categories(db)
    except Exception:
        db.rollback()
        logger.warning("Fixora catalog sync skipped because the database is unavailable.")
    finally:
        db.close()

    if _offer_expiry_task is None or _offer_expiry_task.done():
        _offer_expiry_task = asyncio.create_task(_offer_expiry_worker())

    try:
        yield
    finally:
        if _offer_expiry_task is not None:
            _offer_expiry_task.cancel()
            try:
                await _offer_expiry_task
            except asyncio.CancelledError:
                pass
            _offer_expiry_task = None


app = FastAPI(
    title="Fixora API",
    description="AI-powered local service assistance and provider matching platform.",
    version="0.1.0",
    swagger_ui_parameters={"persistAuthorization": True},
    lifespan=lifespan,
)
@app.exception_handler(OperationalError)
async def database_unavailable_handler(
    request: Request,
    exc: OperationalError,
):
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Fixora cannot reach its database right now. Check the backend "
                "DATABASE_URL host and network/DNS connection, then retry."
            )
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"^https?://(?:localhost|127\.0\.0\.1|10(?:\.\d{1,3}){3}|"
        r"192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(:\d+)?$"
    ),
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "https://fixora-1-f23p.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_private_network=True,
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(admin_router)
app.include_router(tasks_router)
app.include_router(assistant_router)
app.include_router(photo_diagnosis_router)
app.include_router(pricing_router)
app.include_router(providers_router)
app.include_router(provider_skills_router)
app.include_router(provider_availability_router)
app.include_router(matching_router)
app.include_router(bookings_router)
app.include_router(booking_chat_router)
app.include_router(provider_identity_router)
app.include_router(tracking_router)
app.include_router(booking_lifecycle_router)
app.include_router(notifications_router)
app.include_router(sos_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Fixora API",
        "capabilities": ["admin-setup-v1"],
    }


@app.get("/", include_in_schema=False)
def api_home():
    return {
        "service": "Fixora API",
        "status": "running",
        "health": "/health",
        "documentation": "/docs",
    }

# Socket.IO ASGI entry point
import socketio
from fixora.realtime import sio

socket_app = socketio.ASGIApp(
    sio,
    other_asgi_app=app,
)
