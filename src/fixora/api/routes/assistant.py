import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from fixora.api.assistant_schemas import (
    AssistantExtractRequest,
    AssistantExtractResponse,
    AssistantTaskCreateRequest,
    AssistantTaskCreateResponse,
)
from fixora.api.schemas import TaskResponse
from fixora.auth.dependencies import require_roles
from fixora.database.enums import AssistantIntent, UserRole
from fixora.database.llm_calls import LLMCall
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.assistant_conversation_service import (
    append_conversation_message,
    complete_conversation,
    create_conversation,
    get_conversation,
    update_conversation_details,
)
from fixora.services.assistant_service import (
    PROMPT_VERSION,
    extract_task_details_with_metadata,
)
from fixora.services.assistant_task_service import create_task_from_assistant
from fixora.services.dispatch_service import dispatch_task_offers
from fixora.services.pricing_service import estimate_cost

router = APIRouter(prefix="/assistant", tags=["Assistant"])

@router.post(
    "/extract",
    response_model=AssistantExtractResponse,
    status_code=status.HTTP_200_OK,
)
def extract_customer_task(
    request: AssistantExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    try:
        if request.conversation_id is None:
            conversation = create_conversation(
                db=db,
                customer_id=current_user.id,
                language=request.language.value,
            )
        else:
            conversation = get_conversation(
                db=db,
                conversation_id=request.conversation_id,
                customer_id=current_user.id,
            )

            if conversation is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found or no longer active.",
                )

            if conversation.language != request.language.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Conversation language cannot be changed.",
                )

        conversation_history = list(conversation.messages or [])
        existing_details = dict(conversation.extracted_details or {})

        result = extract_task_details_with_metadata(
            db=db,
            request=request,
            conversation_history=conversation_history,
            existing_details=existing_details,
        )

        response = result.response
        is_private_document_delivery = (
            response.extracted_details.category_name or ""
        ).casefold() == "document delivery"

        if is_private_document_delivery:
            # Keep service logistics, but never retain free text for a private
            # document request in the conversation record.
            conversation.messages = []
        else:
            append_conversation_message(
                db=db,
                conversation=conversation,
                role="user",
                content=request.message,
            )

        if response.intent == AssistantIntent.CREATE_TASK:
            extracted_details = response.extracted_details.model_dump(mode="json")
            if is_private_document_delivery:
                extracted_details["special_requirements"] = {}
            update_conversation_details(
                db=db,
                conversation=conversation,
                extracted_details=extracted_details,
            )

        assistant_message = (
            "Private document delivery details updated. Document contents are not stored."
            if is_private_document_delivery
            else response.clarification_question or "Your request details have been updated."
        )

        append_conversation_message(
            db=db,
            conversation=conversation,
            role="assistant",
            content=assistant_message,
        )

        db.commit()
        db.refresh(conversation)

        return response.model_copy(update={"conversation_id": conversation.id})

    except HTTPException:
        db.rollback()
        raise

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Assistant service is currently unavailable.",
        ) from exc

    except Exception:
        db.rollback()
        raise

@router.post(
    "/tasks",
    response_model=AssistantTaskCreateResponse,
    status_code=status.HTTP_200_OK,
)
def create_customer_task_with_assistant(
    request: AssistantTaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    conversation = None

    try:
        conversation_history = []
        existing_details = {}

        if request.conversation_id is not None:
            conversation = get_conversation(
                db=db,
                conversation_id=request.conversation_id,
                customer_id=current_user.id,
            )

            if conversation is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found or no longer active.",
                )

            if conversation.language != request.language.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Conversation language cannot be changed.",
                )

            conversation_history = list(conversation.messages or [])
            existing_details = dict(conversation.extracted_details or {})

        extraction_request = AssistantExtractRequest(
            message=request.message,
            language=request.language,
            conversation_id=request.conversation_id,
        )

        # Preserve compatibility with existing two-argument mocks
        # and the original standalone task-creation flow.
        if conversation is None:
            result = extract_task_details_with_metadata(
                db,
                extraction_request,
            )
        else:
            result = extract_task_details_with_metadata(
                db=db,
                request=extraction_request,
                conversation_history=conversation_history,
                existing_details=existing_details,
            )

        response = result.response
        location_updates = {}
        if request.pickup_locality:
            location_updates["pickup_locality"] = request.pickup_locality
        if request.dropoff_locality:
            location_updates["dropoff_locality"] = request.dropoff_locality
        if location_updates:
            response = response.model_copy(
                update={
                    "extracted_details": response.extracted_details.model_copy(
                        update=location_updates
                    )
                }
            )

        if (
            response.intent == AssistantIntent.CREATE_TASK
            and response.ready_for_task_creation
            and not response.extracted_details.pickup_locality
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Please select a pickup location before creating the task.",
            )

        handoff_code = None
        handoff_code_hash = None
        start_work_code = None
        start_work_code_hash = None
        category = (
            db.get(ServiceCategory, response.category_id)
            if response.category_id is not None
            else None
        )
        category_name = category.name.casefold() if category is not None else ""
        if response.intent == AssistantIntent.CREATE_TASK and response.ready_for_task_creation:
            start_work_code = f"{secrets.randbelow(10_000):04d}"
            start_work_code_hash = hashlib.sha256(start_work_code.encode("utf-8")).hexdigest()
        needs_dropoff = any(
            term in category_name
            for term in ("delivery", "courier", "pickup / drop", "service drop", "airport pickup")
        )
        if (
            response.intent == AssistantIntent.CREATE_TASK
            and response.ready_for_task_creation
            and needs_dropoff
        ):
            if not response.extracted_details.dropoff_locality:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Please add the drop-off area to continue with this delivery.",
                )
        if (
            response.intent == AssistantIntent.CREATE_TASK
            and response.ready_for_task_creation
            and category_name == "document delivery"
        ):
            handoff_code = f"{secrets.randbelow(100_000_000):08d}"
            handoff_code_hash = hashlib.sha256(handoff_code.encode("utf-8")).hexdigest()

        if conversation is not None:
            if handoff_code:
                conversation.messages = []
            else:
                last_message = conversation_history[-1] if conversation_history else None

                if not (
                    last_message
                    and last_message.get("role") == "user"
                    and last_message.get("content") == request.message
                ):
                    append_conversation_message(
                        db=db,
                        conversation=conversation,
                        role="user",
                        content=request.message,
                    )

            if response.intent == AssistantIntent.CREATE_TASK:
                conversation_details = response.extracted_details.model_dump(mode="json")
                if handoff_code:
                    conversation_details["special_requirements"] = {}
                update_conversation_details(
                    db=db,
                    conversation=conversation,
                    extracted_details=conversation_details,
                )

        response = response.model_copy(update={"conversation_id": request.conversation_id})

        if response.intent != AssistantIntent.CREATE_TASK or not response.ready_for_task_creation:
            if conversation is not None:
                assistant_message = (
                    response.clarification_question or "I need more information to continue."
                )

                append_conversation_message(
                    db=db,
                    conversation=conversation,
                    role="assistant",
                    content=assistant_message,
                )
                db.commit()

            return AssistantTaskCreateResponse(
                extraction=response,
                task=None,
            )

        task_requirements = (
            {} if handoff_code else dict(response.extracted_details.special_requirements or {})
        )
        # FIX: plain code bhi save karo - warna refresh ke baad customer OTP dekh hi nahi payega
        # Hash verify ke liye, plain code dobara dikhane ke liye
        task_requirements["work_start"] = {
            "required": True,
            "code_sha256": start_work_code_hash,
            "code": start_work_code,
            "verified_at": None,
        }
        task_requirements["cost_tracking"] = estimate_cost(category.name if category else None)
        if handoff_code:
            task_requirements["privacy_mode"] = "sealed_document_handoff"
            task_requirements["secure_handoff"] = {
                "required": True,
                "code_sha256": handoff_code_hash,
                "code": handoff_code,
                "verified_at": None,
            }

        task = create_task_from_assistant(
            db=db,
            customer_id=current_user.id,
            extraction=response.model_copy(
                update={
                    "extracted_details": response.extracted_details.model_copy(
                        update={"special_requirements": task_requirements}
                    )
                }
            ),
            raw_text=request.message,
            pickup_lat=request.pickup_lat,
            pickup_lng=request.pickup_lng,
            dropoff_lat=request.dropoff_lat,
            dropoff_lng=request.dropoff_lng,
            commit=False,
        )

        db.add(
            LLMCall(
                task_id=task.id,
                prompt_version=PROMPT_VERSION,
                model=result.model,
                latency_ms=result.latency_ms,
                tokens_in=result.tokens_in,
                tokens_out=result.tokens_out,
                valid_json=result.valid_json,
                used_fallback=response.used_fallback,
            )
        )

        if conversation is not None:
            if handoff_code:
                conversation.messages = [
                    {
                        "role": "assistant",
                        "content": (
                            "Private sealed delivery request created. "
                            "Document contents are not stored."
                        ),
                    }
                ]
            else:
                append_conversation_message(
                    db=db,
                    conversation=conversation,
                    role="assistant",
                    content="Your task has been created successfully.",
                )
            complete_conversation(db, conversation)

        # Ensure the newly created task is visible to the dispatch query.
        db.flush()

        # Create provider choices in the same transaction as the task so that
        # the customer dashboard and provider feed cannot get out of sync.
        dispatch_task_offers(db, task.id)
        db.commit()
        db.refresh(task)

        return AssistantTaskCreateResponse(
            extraction=response,
            task=TaskResponse.model_validate(task),
            start_work_code=start_work_code,
            handoff_code=handoff_code,
        )

    except HTTPException:
        db.rollback()
        raise

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Assistant service is currently unavailable.",
        ) from exc

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise