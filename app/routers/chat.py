from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
)
from sqlalchemy.orm import Session

from app.agents.supervisor import (
    run_general_agent,
    run_multi_agent_system,
)
from app.database import get_db
from app.genai_client import MODEL
from app.schemas import (
    ChatRequest,
    ChatResponse,
)


router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"],
)


# =========================================================
# CHAT ENDPOINT
# =========================================================

@router.post(
    "",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    """
    Route the request through the plain-Python multi-agent
    system when database mode is enabled.

    Database mode enabled:

    Supervisor
        -> Employee Read Agent
        -> Employee Write Agent
        -> General Agent

    Database mode disabled:

    General Agent directly
    """

    try:
        cleaned_prompt = (
            request.prompt.strip()
        )

        if not cleaned_prompt:
            raise ValueError(
                "Prompt cannot be empty."
            )

        # -------------------------------------------------
        # DATABASE MODE
        # -------------------------------------------------

        if request.use_database:
            result = run_multi_agent_system(
                prompt=cleaned_prompt,
                db=db,
            )

        # -------------------------------------------------
        # GENERAL MODE
        # -------------------------------------------------

        else:
            result = run_general_agent(
                prompt=cleaned_prompt,
            )

        print(
            "Chat selected agent:",
            result.get(
                "selected_agent",
                "UNKNOWN",
            ),
        )

        print(
            "Chat retrieval type:",
            result.get(
                "retrieval_type",
                "UNKNOWN",
            ),
        )

        print(
            "Chat executed tools:",
            result.get(
                "executed_tools",
                [],
            ),
        )

        return ChatResponse(
            success=True,
            answer=result["answer"],
            model=MODEL,
            grounded=result.get(
                "grounded",
                False,
            ),
            retrieval_type=result.get(
                "retrieval_type"
            ),
            selected_agent=result.get(
                "selected_agent"
            ),
            database_changed=result.get(
                "database_changed",
                False,
            ),
            executed_tools=result.get(
                "executed_tools",
                [],
            ),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=str(error),
        )

    except AuthenticationError:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "The Generative Engine rejected "
                "the API key."
            ),
        )

    except PermissionDeniedError:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "Access to the selected model "
                "was denied."
            ),
        )

    except RateLimitError:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "The Generative Engine rate limit "
                "was reached. Try again shortly."
            ),
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=(
                status.HTTP_504_GATEWAY_TIMEOUT
            ),
            detail=(
                "The Generative Engine request "
                "timed out."
            ),
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Could not connect to the "
                "Generative Engine."
            ),
        )

    except APIStatusError as error:
        print(
            "Generative Engine status error:",
            error.status_code,
        )

        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "The Generative Engine returned "
                f"status {error.status_code}."
            ),
        )

    except Exception as error:
        print(
            "Unexpected multi-agent chatbot error:",
            type(error).__name__,
            str(error),
        )

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail=(
                "The multi-agent chatbot could "
                "not process the request."
            ),
        )