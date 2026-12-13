import base64
import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.users import User
from fixora.services.groq_client import get_groq_client, get_groq_vision_model
from fixora.services.pricing_service import estimate_cost, estimate_duration

router = APIRouter(prefix="/assistant", tags=["Photo diagnosis"])

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


@router.post("/diagnose-photo")
def diagnose_service_photo(
    photo: UploadFile = File(...),
    service_hint: str = Form(default="Home repair"),
    language: str = Form(default="en"),
    _current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """Analyze a selected image transiently; never write it to task storage."""
    content_type = (photo.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Use a JPEG, PNG, or WebP photo.",
        )

    image_bytes = photo.file.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The selected photo is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            "Choose a photo smaller than 5 MB.",
        )

    image_url = (
        f"data:{content_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
    )
    language_label = {
        "en": "English",
        "hi": "Hindi",
        "mr": "Marathi",
        "ur": "Urdu",
        "hl": "Hinglish written in Roman Hindi",
    }.get(language, "English")
    prompt = (
        "Inspect this photo for a visible household or personal-service issue. "
        "Do not claim certainty when the image is unclear. Do not infer hidden damage. "
        "Recommend a service only from the visible evidence. Avoid repair instructions "
        "that could cause electric shock, fire, injury, or property damage. Return JSON "
        "with keys diagnosis (short plain-language observation), suggested_service "
        "(short service name), confidence (low/medium/high), urgency (routine/urgent), "
        "and safety_note (short warning or empty string). User-selected service hint: "
        f"{service_hint[:80]}. Reply in {language_label}. Do not identify people or read personal documents."
    )

    try:
        result = get_groq_client().chat.completions.create(
            model=get_groq_vision_model(),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_completion_tokens=400,
        )
        content = result.choices[0].message.content or "{}"
        diagnosis = json.loads(content)
    except RuntimeError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Photo diagnosis needs a configured Groq API key and vision model.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "The photo could not be analyzed right now. Try again or choose a service manually.",
        ) from exc
    finally:
        photo.file.close()

    suggested_service = str(diagnosis.get("suggested_service") or service_hint)[:100]
    return {
        "diagnosis": str(diagnosis.get("diagnosis") or "The image needs a closer look.")[:500],
        "suggested_service": suggested_service,
        "confidence": str(diagnosis.get("confidence") or "low").lower(),
        "urgency": str(diagnosis.get("urgency") or "routine").lower(),
        "safety_note": str(diagnosis.get("safety_note") or "")[:300],
        "cost_estimate": estimate_cost(suggested_service),
        "estimated_time": estimate_duration(suggested_service),
        "image_saved": False,
    }
