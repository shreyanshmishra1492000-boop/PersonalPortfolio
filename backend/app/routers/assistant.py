import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from openai import (
    APIConnectionError,
    APIStatusError,
    APIError,
    APITimeoutError,
)
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
)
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

router = APIRouter(
    prefix="/assistant",
    tags=["assistant"],
)


@router.post("/chat", response_model=AssistantChatResponse)
def post_chat(
    payload: AssistantChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AssistantChatResponse:

    # Validate visitor messages
    if any(
        turn.role == "user"
        and len(turn.content) > settings.assistant_max_input_chars
        for turn in payload.messages
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Each visitor message must be "
                f"{settings.assistant_max_input_chars} "
                "characters or fewer."
            ),
        )

    # Select the configured provider's API key
    api_key = settings.assistant_api_key

    if api_key is None:
        logger.error(
            "%s API key is not configured.",
            settings.assistant_provider,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The portfolio assistant is not configured.",
        )

    # Identify the visitor
    client_host = (
        request.client.host if request.client else "unknown"
    )

    # Check rate limits and daily request budget
    decision = reserve_assistant_request(
        db,
        client_host,
        api_key.get_secret_value(),
        settings,
    )

    if not decision.allowed:
        headers = (
            {"Retry-After": str(decision.retry_after)}
            if decision.retry_after is not None
            else None
        )

        logger.warning("Assistant request limit reached.")

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                decision.detail
                or "Assistant request limit reached."
            ),
            headers=headers,
        )

    try:
        # Retrieve published portfolio context
        public_context = build_public_context(
            db,
            settings.assistant_max_context_chars,
        )

        logger.info(
            "Assistant request. Provider: %s, Model: %s",
            settings.assistant_provider,
            settings.assistant_model,
        )

        # Generate grounded AI response
        reply, prompt_tokens, completion_tokens = (
            create_assistant_reply(
                payload.messages,
                settings,
                public_context,
            )
        )

    except AssistantContextTooLargeError as error:
        logger.error(
            "Published portfolio content exceeds "
            "the assistant context limit."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The assistant is unavailable because published "
                "portfolio content exceeds its context limit."
            ),
        ) from error

    except APITimeoutError as error:
        logger.warning(
            "%s assistant request timed out.",
            settings.assistant_provider,
        )

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=(
                "The assistant took too long to respond. "
                "Please try again."
            ),
        ) from error

    except APIStatusError as error:
        logger.warning(
            "%s returned HTTP %s. "
            "Error code: %s. Request ID: %s",
            settings.assistant_provider,
            error.status_code,
            getattr(error, "code", None),
            getattr(error, "request_id", None),
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error

    except APIConnectionError as error:
        logger.warning(
            "%s connection failed (%s).",
            settings.assistant_provider,
            type(error).__name__,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error

    except APIError as error:
        logger.warning(
            "%s assistant request failed (%s).",
            settings.assistant_provider,
            type(error).__name__,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant provider is temporarily unavailable.",
        ) from error

    except EmptyAssistantResponseError as error:
        logger.warning(
            "Assistant returned no usable content."
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "The assistant could not produce a response. "
                "Please try again."
            ),
        ) from error

    # Verify usage reservation
    if decision.usage_date is None:
        raise RuntimeError(
            "Assistant usage reservation did not include its UTC date."
        )

    # Record token consumption
    record_assistant_tokens(
        db,
        usage_date=decision.usage_date,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )

    logger.info(
        "Assistant response generated successfully. "
        "Provider: %s, Prompt tokens: %s, Completion tokens: %s",
        settings.assistant_provider,
        prompt_tokens,
        completion_tokens,
    )

    return AssistantChatResponse(reply=reply)