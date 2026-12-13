
import re
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from fixora.database.enums import PreferredLanguage, UserRole


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    preferred_language: PreferredLanguage = PreferredLanguage.ENGLISH
    admin_setup_code: str | None = Field(default=None, min_length=1, max_length=256)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("A valid email address is required.")
        return value


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("A valid email address is required.")
        return value


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    role: UserRole
    preferred_language: PreferredLanguage
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class TaskCreateRequest(BaseModel):
    category_id: UUID
    raw_text: str = Field(min_length=1, max_length=2000)
    language: PreferredLanguage = PreferredLanguage.ENGLISH

    pickup_locality: str = Field(min_length=1, max_length=150)
    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)

    dropoff_locality: str | None = Field(default=None, max_length=150)
    dropoff_lat: float | None = Field(default=None, ge=-90, le=90)
    dropoff_lng: float | None = Field(default=None, ge=-180, le=180)

    window_start: datetime
    window_end: datetime
    duration_min: int = Field(gt=0)

    special_requirements: dict = Field(default_factory=dict)

    @field_validator("raw_text", "pickup_locality")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("dropoff_locality")
    @classmethod
    def normalize_dropoff_locality(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_task_details(self):
        if (self.dropoff_lat is None) != (self.dropoff_lng is None):
            raise ValueError(
                "Both drop-off latitude and longitude must be provided together."
            )

        if self.dropoff_lat is not None and self.dropoff_locality is None:
            raise ValueError("Drop-off locality is required with drop-off coordinates.")

        if self.window_start.tzinfo is None or self.window_start.utcoffset() is None:
            raise ValueError("Window start must include a timezone.")

        if self.window_end.tzinfo is None or self.window_end.utcoffset() is None:
            raise ValueError("Window end must include a timezone.")

        india_tz = ZoneInfo("Asia/Kolkata")
        start_local = self.window_start.astimezone(india_tz)
        end_local = self.window_end.astimezone(india_tz)

        if end_local <= start_local:
            raise ValueError("Window end must be after window start.")

        if start_local.date() != end_local.date():
            raise ValueError("Tasks cannot cross midnight.")

        return self


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_id: UUID
    category_id: UUID
    raw_text: str
    language: str
    pickup_locality: str
    pickup_lat: float
    pickup_lng: float
    dropoff_locality: str | None
    dropoff_lat: float | None
    dropoff_lng: float | None
    window_start: datetime
    window_end: datetime
    duration_min: int
    special_requirements: dict
    status: str
    is_synthetic: bool
    created_at: datetime

    @field_serializer("special_requirements")
    def hide_private_handoff_digest(self, value: dict) -> dict:
        """Never expose one-time OTP digests in task responses."""
        requirements = dict(value or {})
        for key in ("secure_handoff", "work_start"):
            digest_record = requirements.get(key)
            if isinstance(digest_record, dict):
                digest_record = dict(digest_record)
                digest_record.pop("code_sha256", None)
                requirements[key] = digest_record
        return requirements

class ProviderCreateRequest(BaseModel):
    service_radius_km: float = Field(gt=0, le=100)
    base_lat: float = Field(ge=-90, le=90)
    base_lng: float = Field(ge=-180, le=180)
    max_daily_minutes: int = Field(gt=0, le=1440)


class ProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    service_radius_km: float
    base_lat: float
    base_lng: float
    max_daily_minutes: int
    rating_sum: float
    rating_count: int
    verification_status: str

class ProviderBookingResponse(BaseModel):
    booking_id: UUID
    task_id: UUID
    status: str
    scheduled_start: datetime
    scheduled_end: datetime
    match_score: float
    explanation: dict

    customer_id: UUID
    customer_name: str
    task_description: str
    category_name: str
    pickup_locality: str
    dropoff_locality: str | None
    duration_min: int
    task_status: str
    cost_tracking: dict = Field(default_factory=dict)
