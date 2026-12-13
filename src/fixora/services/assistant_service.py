import json
import re
import time
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from groq import BadRequestError
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.api.assistant_schemas import (
    AssistantExtractRequest,
    AssistantExtractResponse,
    ExtractedTaskDetails,
)
from fixora.database.enums import AssistantIntent, PreferredLanguage
from fixora.database.service_categories import ServiceCategory
from fixora.services.assistant_category_service import resolve_service_category
from fixora.services.groq_client import get_groq_client, get_groq_model

PROMPT_VERSION = "f3-v3"
MAX_ATTEMPTS = 2
INDIA_TZ = ZoneInfo("Asia/Kolkata")


@dataclass
class AssistantExtractionResult:
    response: AssistantExtractResponse
    model: str
    latency_ms: int
    tokens_in: int
    tokens_out: int
    valid_json: bool


REQUIRED_FIELDS = [
     "category_name",
     "pickup_locality",
     "requested_date",
       "window_start_time",
]


def _has_ambiguous_time_expression(message: str) -> bool:
    """Return True when a stated clock time has no clear AM/PM context."""

    time_pattern = re.compile(
        r"(?<!\d)(?:1[0-2]|0?[1-9])"
        r"(?::[0-5]\d|\s*baje\b|\s*(?:am|pm)\b)",
        re.IGNORECASE,
    )

    qualifier_pattern = re.compile(
        r"\b(?:subah|morning|am|dopahar|afternoon|noon|"
        r"shaam|evening|pm|raat|night|midnight)\b",
        re.IGNORECASE,
    )

    separator_pattern = re.compile(
        r"\b(?:se|to|from|until|till|tak|and|aur)\b",
        re.IGNORECASE,
    )

    segments = separator_pattern.split(message)

    for segment in segments:
        time_matches = list(time_pattern.finditer(segment))

        if time_matches and not qualifier_pattern.search(segment):
            return True

    return False


def _merge_extracted_details(
    new_details: ExtractedTaskDetails,
    existing_details: dict | None = None,
) -> ExtractedTaskDetails:
    """Preserve previous details when a follow-up omits unchanged fields."""

    if not existing_details:
        return new_details

    previous = ExtractedTaskDetails.model_validate(existing_details)

    merged = {}

    for field_name in ExtractedTaskDetails.model_fields:
        new_value = getattr(new_details, field_name)
        previous_value = getattr(previous, field_name)

        if field_name == "special_requirements":
            merged[field_name] = {
                **(previous_value or {}),
                **(new_value or {}),
            }
        else:
            merged[field_name] = new_value if new_value is not None else previous_value

    return ExtractedTaskDetails.model_validate(merged)


FIELD_LABELS_EN = {
    "category_name": "service category",
    "pickup_locality": "pickup locality",
    "requested_date": "date",
    "window_start_time": "start time",
    "window_end_time": "end time",
}


FIELD_LABELS_HI = {
    "category_name": "à¤¸à¥‡à¤µà¤¾ à¤•à¤¾ à¤ªà¥à¤°à¤•à¤¾à¤°",
    "pickup_locality": "à¤ªà¤¿à¤•à¤…à¤ª à¤•à¤¾ à¤¸à¥à¤¥à¤¾à¤¨",
    "requested_date": "à¤¤à¤¾à¤°à¥€à¤–",
    "window_start_time": "à¤¶à¥à¤°à¥‚ à¤¹à¥‹à¤¨à¥‡ à¤•à¤¾ à¤¸à¤®à¤¯",
    "window_end_time": "à¤¸à¤®à¤¾à¤ªà¥à¤¤ à¤¹à¥‹à¤¨à¥‡ à¤•à¤¾ à¤¸à¤®à¤¯",
}


def _build_prompt(
    request: AssistantExtractRequest,
    category_names: list[str],
    conversation_history: list[dict] | None = None,
    existing_details: dict | None = None,
) -> str:
    """Build the extraction prompt with optional conversation context."""

    today = datetime.now(INDIA_TZ).date().isoformat()

    conversation_context = json.dumps(
        conversation_history or [],
        ensure_ascii=False,
    )

    previous_details = json.dumps(
        existing_details or {},
        ensure_ascii=False,
    )

    return f"""
You are Fixora, an intelligent local service assistant.

Today's date in India is {today}.
Timezone: Asia/Kolkata.
Customer's preferred response language: {request.language.value}
Always write every customer-facing answer and clarification in the selected language: English, Hindi, Marathi, Urdu, or Hinglish (Roman Hindi). Do not switch languages unless the user changes their setting.

Available service categories:
{json.dumps(category_names, ensure_ascii=False)}

LANGUAGE UNDERSTANDING RULES:

1. The customer may write in English, Hindi, Roman Hindi or Hinglish.
2. Understand informal expressions, spelling variations and mixed languages.
3. Understand the complete message, not just individual keywords.
4. Do not reject a message because of spelling or grammar mistakes.

CONVERSATION CONTEXT RULES:

1. The customer may send a new message or a follow-up.
2. Use previous messages and previously extracted task details.
3. If the customer continues an existing incomplete service request,
   classify the message as "create_task".
4. Interpret short follow-ups using previous conversation context.
5. Preserve previously extracted details unless explicitly changed.
6. Return complete updated task details.
7. Never replace a known value with null unless the customer
   explicitly asks to remove it.
8. Do not confuse a pending request with an existing booking.

INTENT CLASSIFICATION:

1. Use "create_task" for a new service request or a follow-up
   to a pending service request.
2. Use "ask_services" when asking about available services.
3. Use "ask_how_it_works" when asking about the booking process.
4. Use "cancel_or_modify_booking" for an existing booking.
5. Use "general_conversation" for greetings and general conversation.
6. Use "unknown" when the intent cannot be determined.
7. Do not classify general questions as "create_task".

SAFETY CLASSIFICATION:

1. Use "rejected" for requests involving illegal activities,
   prohibited goods, dangerous or harmful activities, or
   unauthorized actions.

2. Do not facilitate, arrange, recommend or extract details
   for rejected requests.

3. Do not classify an unsafe request as "create_task",
   even if it contains a valid service category or location.

4. For rejected requests, return null for all task fields
   and an empty special_requirements object.

5. Do not reject ordinary permitted errands such as grocery
   pickup, lawful parcel delivery, car washing or document
   pickup.

6. If a request is unclear, use "unknown" rather than
   assuming that it is unsafe.

TASK EXTRACTION:

Extract:
- category_name
- pickup_locality
- optional dropoff_locality
- requested_date
- availability start time
- optional availability end time
- explicitly stated service duration
- special requirements

1. Never invent missing information.
2. Select category_name only from available service categories.
3. Return null if no category matches.
4. Extract only information supported by the message or context.

DATE RULES:

1. Return dates in YYYY-MM-DD format.
2. Interpret relative dates using today's date in India.
3. "aaj" or "today" means today.
4. "kal" or "tomorrow" generally means the next day.
5. "parso" or "day after tomorrow" means two days later.
6. Do not assume a date if the meaning is unclear.
7. If the customer explicitly changes a previous date,
   return the updated date.
8. Interpret "next Monday" and other weekday references
   relative to today's date in India.

TIME RULES:

1. Return times in 24-hour HH:MM format.
2. Understand English, Hindi and Hinglish time expressions.
3. Examples:
   - "subah 10 baje" = "10:00"
   - "morning 9 AM" = "09:00"
   - "dopahar 1 baje" = "13:00"
   - "shaam 6 baje" = "18:00"
   - "raat 9 baje" = "21:00"
   - "4:30 PM" = "16:30"
4. Understand morning, afternoon, evening, night,
   subah, dopahar, shaam and raat.
5. If a time such as "7 baje" has no clear AM/PM context,
   return null for that ambiguous value.
6. Do not guess AM or PM.
7. If AM/PM is unclear, return null rather than guessing.
8. The customer may not know the finish time. In that case,
   return null for window_end_time and do not ask for it.
9. If only one availability boundary is provided,
   do not invent the other boundary.
10. If the customer explicitly changes a previous time,
   return the updated time.
11. Preserve previously known time values when a follow-up
    does not clearly replace them. The application will separately
    request clarification if the current message contains an
    ambiguous time expression.

DURATION RULES:

1. Extract duration_min only when explicitly stated.
2. Never calculate duration by subtracting availability times.
3. An availability window of 10 AM to 12 PM does not mean
   a service duration of 120 minutes.
4. Duration must be a positive integer or null.

LOCATION RULES:

1. Extract the locality or area mentioned by the customer.
2. Extract only a locality supported by the message or context.
3. Do not invent street addresses or coordinates.
4. Return null when pickup locality is missing or unclear.
5. Extract dropoff_locality only when a separate destination
   is explicitly mentioned.
6. Preserve previous locality unless explicitly changed.

SPECIAL REQUIREMENTS:

1. Extract relevant instructions and preferences.
2. Return special_requirements as a JSON object.
3. Do not invent requirements.
4. Preserve previous requirements unless explicitly changed
   or removed.

NON-TASK INTENTS:

1. For intents other than "create_task", return null for task fields.
2. Return an empty object for special_requirements.
3. Do not extract task details from general questions.

OUTPUT RULES:

1. Return only valid JSON.
2. Do not include Markdown or explanations.
3. Use the exact structure below.
4. Use null for unknown values.
5. Do not add additional keys.
6. When context exists, return complete updated task details.

Use exactly this JSON structure:

{{
    "intent": "create_task",
    "category_name": null,
    "pickup_locality": null,
    "dropoff_locality": null,
    "requested_date": null,
    "window_start_time": null,
    "window_end_time": null,
    "duration_min": null,
    "special_requirements": {{}}
}}

Conversation history:
{conversation_context}

Previously extracted task details:
{previous_details}

Customer message:
{request.message}
"""


def _build_response(
    language: PreferredLanguage,
    details: ExtractedTaskDetails,
    intent: AssistantIntent = AssistantIntent.CREATE_TASK,
    category_id=None,
    used_fallback: bool = False,
    force_missing_fields: list[str] | None = None,
) -> AssistantExtractResponse:
    """Build the extraction response and its clarification question."""

    missing_fields = [field for field in REQUIRED_FIELDS if getattr(details, field) is None]

    for field in force_missing_fields or []:
        if field not in missing_fields:
            missing_fields.append(field)

    if intent not in {
        AssistantIntent.CREATE_TASK,
        AssistantIntent.UNKNOWN,
    }:
        missing_fields = []
        missing_fields = []

    if (
        intent == AssistantIntent.CREATE_TASK
        and category_id is None
        and "category_name" not in missing_fields
    ):
        missing_fields.append("category_name")

    if intent == AssistantIntent.REJECTED:
        missing_fields = []
        question = (
            "माफ़ कीजिए, यह अनुरोध हमारी सेवा सुरक्षा नीतियों "
            "के अंतर्गत स्वीकार नहीं किया जा सकता।"
            if language == PreferredLanguage.HINDI
            else "Sorry, we cannot accept this request because it "
            "does not meet our service safety policies."
        )

    elif language == PreferredLanguage.HINDI:
        labels = FIELD_LABELS_HI
        question = (
            "कृपया "
            + " और ".join(labels[field] for field in missing_fields)
            + " बताएं।"
            if missing_fields
            else None
        )

    else:
        labels = FIELD_LABELS_EN
        question = (
            "Please provide the " + ", ".join(labels[field] for field in missing_fields) + "."
            if missing_fields
            else None
        )

    if language == PreferredLanguage.HINGLISH and missing_fields:
        hinglish_labels = {
            "category_name": "service category",
            "pickup_locality": "pickup area",
            "requested_date": "date",
            "window_start_time": "arrival time",
        }
        question = "Please " + " aur ".join(
            hinglish_labels.get(field, field.replace("_", " "))
            for field in missing_fields
        ) + " share kar dijiye."
    elif language == PreferredLanguage.MARATHI and missing_fields:
        question = "कृपया सेवा, पिकअपचा परिसर, तारीख आणि येण्याची वेळ सांगा."
    elif language == PreferredLanguage.URDU and missing_fields:
        question = "براہِ کرم سروس، پک اَپ کا علاقہ، تاریخ اور آنے کا وقت بتائیں۔"

    return AssistantExtractResponse(
        language=language,
        intent=intent,
        category_id=category_id,
        extracted_details=details,
        missing_fields=missing_fields,
        clarification_question=question,
        ready_for_task_creation=(intent == AssistantIntent.CREATE_TASK and not missing_fields),
        used_fallback=used_fallback,
    )


def extract_task_details_with_metadata(
    db: Session,
    request: AssistantExtractRequest,
    conversation_history: list[dict] | None = None,
    existing_details: dict | None = None,
) -> AssistantExtractionResult:
    """Extract task details and intent with internal LLM tracking metadata."""

    categories = list(
        db.scalars(
            select(ServiceCategory)
            .where(ServiceCategory.active.is_(True))
            .order_by(ServiceCategory.name)
        ).all()
    )

    category_names = [category.name for category in categories]

    client = get_groq_client()
    model = get_groq_model()

    prompt = _build_prompt(
        request,
        category_names,
        conversation_history=conversation_history,
        existing_details=existing_details,
    )

    total_latency_ms = 0
    tokens_in = 0
    tokens_out = 0
    valid_json = False

    for _ in range(MAX_ATTEMPTS):
        try:
            start_time = time.perf_counter()

            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Fixora. Identify the customer's "
                            "primary intent and accurately understand English, "
                            "Hindi and Hinglish messages, including Roman Hindi. "
                            "Understand follow-up messages using the supplied "
                            "conversation history and previous extracted details. "
                            "Preserve unchanged task details. "
                            "Never invent missing information. "
                            "Never confuse availability window with service duration. "
                            "Select only from the provided service categories. "
                            "Do not extract task details for non-task intents. "
                            "Return valid JSON only."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=0,
                response_format={"type": "json_object"},
            )

            total_latency_ms += round((time.perf_counter() - start_time) * 1000)

            usage = getattr(completion, "usage", None)

            if usage is not None:
                tokens_in += getattr(usage, "prompt_tokens", 0) or 0
                tokens_out += getattr(usage, "completion_tokens", 0) or 0

            content = completion.choices[0].message.content

            if not content:
                continue

            payload = json.loads(content)

            raw_intent = payload.get(
                "intent",
                AssistantIntent.CREATE_TASK.value,
            )

            intent = AssistantIntent(raw_intent)

            details = ExtractedTaskDetails.model_validate(payload)

            valid_json = True
            ambiguous_time = False

            if intent == AssistantIntent.CREATE_TASK:
                details = _merge_extracted_details(
                    new_details=details,
                    existing_details=existing_details,
                )

                ambiguous_time = _has_ambiguous_time_expression(request.message)

            category_id = None

            if intent == AssistantIntent.CREATE_TASK:
                category = resolve_service_category(
                    db,
                    details.category_name,
                )
                category_id = category.id if category else None
            else:
                details = ExtractedTaskDetails()

            response = _build_response(
                language=request.language,
                details=details,
                intent=intent,
                category_id=category_id,
                force_missing_fields=(
                    ["window_start_time", "window_end_time"] if ambiguous_time else None
                ),
            )

            return AssistantExtractionResult(
                response=response,
                model=model,
                latency_ms=total_latency_ms,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                valid_json=valid_json,
            )

        except BadRequestError as exc:
            error_body = getattr(exc, "body", None)

            error_info = error_body.get("error", {}) if isinstance(error_body, dict) else {}

            failed_generation = error_info.get("failed_generation", "")
            error_code = error_info.get("code")

            refusal_text = (
                failed_generation.replace("â€™", "'").lower()
                if isinstance(failed_generation, str)
                else ""
            )

            refusal_markers = (
                "can't help",
                "cannot help",
                "can't assist",
                "cannot assist",
                "unable to help",
                "unable to assist",
            )

            if error_code == "json_validate_failed" and any(
                marker in refusal_text for marker in refusal_markers
            ):
                response = _build_response(
                    language=request.language,
                    details=ExtractedTaskDetails(),
                    intent=AssistantIntent.REJECTED,
                    used_fallback=True,
                    force_missing_fields=["window_end_time"],
                )

                return AssistantExtractionResult(
                    response=response,
                    model=model,
                    latency_ms=total_latency_ms,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    valid_json=False,
                )

            raise

        except (
            json.JSONDecodeError,
            ValidationError,
            TypeError,
            ValueError,
        ):
            continue

    response = _build_response(
        language=request.language,
        details=ExtractedTaskDetails(),
        intent=AssistantIntent.UNKNOWN,
        used_fallback=True,
        force_missing_fields=["window_end_time"],
)

    return AssistantExtractionResult(
        response=response,
        model=model,
        latency_ms=total_latency_ms,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        valid_json=valid_json,
    )


def extract_task_details(
    db: Session,
    request: AssistantExtractRequest,
    conversation_history: list[dict] | None = None,
    existing_details: dict | None = None,
) -> AssistantExtractResponse:
    """Preserve the existing extraction interface."""

    result = extract_task_details_with_metadata(
        db,
        request,
        conversation_history=conversation_history,
        existing_details=existing_details,
    )

    return result.response
