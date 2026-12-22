import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from openai import APIConnectionError, APIStatusError, APIError, APITimeoutError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse
from app.services.assistant_service import (
    AssistantContextTooLargeError,
    EmptyAssistantResponseError,
    build_public_context,
    create_assistant_reply,
)
from app.services.assistant_usage_service import (
    record_assistant_tokens,
    reserve_assistant_request,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def post_chat(
    payload: AssistantChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AssistantChatResponse:
    if any(
        turn.role == "user" and len(turn.content) > settings.assistant_max_input_chars
        for turn in payload.messages
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Each visitor message must be {settings.assistant_max_input_chars} characters or fewer.",
        )
    if settings.openai_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The portfolio assistant is not configured.",
        )

    client_host = request.client.host if request.client else "unknown"
    decision = reserve_assistant_request(
        db,
        client_host,
        settings.openai_api_key.get_secret_value(),
        settings,
    )
    if not decision.allowed:
        headers = (
            {"Retry-After": str(decision.retry_after)}
            if decision.retry_after is not None
            else None
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=decision.detail or "Assistant request limit reached.",
            headers=headers,
        )

    try:
        public_context = build_public_context(db, settings.assistant_max_context_chars)
        reply, prompt_tokens, completion_tokens = create_assistant_reply(
            payload.messages,
            settings,
            public_context,
        )
    except AssistantContextTooLargeError as error:
        logger.error("Published portfolio content exceeds the assistant context limit.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is unavailable because published portfolio content exceeds its context limit.",
        ) from error
    except APITimeoutError as error:
        logger.warning("OpenAI assistant request timed out (%s).", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="The assistant took too long to respond. Please try again.",
        ) from error
    except APIStatusError as error:
        logger.warning(
            "OpenAI assistant returned HTTP %s.",
            error.status_code,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error
    except APIConnectionError as error:
        logger.warning("OpenAI assistant connection failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error
    except APIError as error:
        logger.warning("OpenAI assistant request failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error
    except EmptyAssistantResponseError as error:
        logger.warning("OpenAI assistant returned no usable content.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant could not produce a response. Please try again.",
        ) from error

    if decision.usage_date is None:
        raise RuntimeError("Assistant usage reservation did not include its UTC date.")
    record_assistant_tokens(
        db,
        usage_date=decision.usage_date,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
    return AssistantChatResponse(reply=reply)
