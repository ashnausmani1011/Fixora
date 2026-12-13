
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from fixora.api.schemas import TaskResponse
from fixora.database.enums import AssistantIntent, PreferredLanguage


class AssistantExtractRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: PreferredLanguage = PreferredLanguage.ENGLISH
    conversation_id: UUID | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty.")
        return value


class ExtractedTaskDetails(BaseModel):
    category_name: str | None = None
    pickup_locality: str | None = None
    dropoff_locality: str | None = None
    requested_date: str | None = None
    window_start_time: str | None = None
    window_end_time: str | None = None
    duration_min: int | None = Field(default=None, gt=0)
    special_requirements: dict = Field(default_factory=dict)


class AssistantExtractResponse(BaseModel):
    language: PreferredLanguage
    intent: AssistantIntent = AssistantIntent.UNKNOWN
    category_id: UUID | None = None
    extracted_details: ExtractedTaskDetails
    missing_fields: list[str] = Field(default_factory=list)
    clarification_question: str | None = None
    ready_for_task_creation: bool = False
    used_fallback: bool = False
    conversation_id: UUID | None = None


class AssistantTaskCreateRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: PreferredLanguage = PreferredLanguage.ENGLISH
    conversation_id: UUID | None = None
    pickup_locality: str | None = Field(default=None, max_length=150)
    dropoff_locality: str | None = Field(default=None, max_length=150)

    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)

    dropoff_lat: float | None = Field(default=None, ge=-90, le=90)
    dropoff_lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty.")
        return value

    @model_validator(mode="after")
    def validate_dropoff_coordinates(self):
        if (self.dropoff_lat is None) != (self.dropoff_lng is None):
            raise ValueError(
                "Both drop-off latitude and longitude must be provided together."
            )
        return self


class AssistantTaskCreateResponse(BaseModel):
    extraction: AssistantExtractResponse
    task: TaskResponse | None = None
    start_work_code: str | None = None
    handoff_code: str | None = None
