import json

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError
)

from sqlalchemy.orm import Session

from ..database import get_db
from ..genai_client import (
    MODEL,
    ask_llm,
    ask_llm_with_context
)
from ..rag_service import (
    retrieve_employee_context
)
from ..schemas import (
    ChatRequest,
    ChatResponse
)


router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"]
)


@router.post(
    "",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Answers general questions or database-grounded
    employee questions.

    All database access is read-only and implemented
    through approved SQLAlchemy queries.
    """

    try:
        if request.use_database:
            retrieved_context = (
                retrieve_employee_context(
                    question=request.prompt,
                    db=db
                )
            )

            context_json = json.dumps(
                retrieved_context,
                ensure_ascii=False,
                indent=2,
                default=str
            )

            answer = ask_llm_with_context(
                question=request.prompt,
                retrieved_context=context_json,
                temperature=0.1,
                max_tokens=1000
            )

            return ChatResponse(
                success=True,
                answer=answer,
                model=MODEL,
                grounded=True,
                retrieval_type=(
                    retrieved_context.get(
                        "retrieval_type"
                    )
                )
            )

        answer = ask_llm(
            prompt=request.prompt,
            temperature=0.2,
            max_tokens=800
        )

        return ChatResponse(
            success=True,
            answer=answer,
            model=MODEL,
            grounded=False,
            retrieval_type=None
        )

    except ValueError as error:
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=str(error)
        )

    except AuthenticationError:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "The Generative Engine rejected "
                "the API key."
            )
        )

    except PermissionDeniedError:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "Access to the selected model "
                "was denied."
            )
        )

    except RateLimitError:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "The Generative Engine rate limit "
                "was reached. Try again shortly."
            )
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=(
                status.HTTP_504_GATEWAY_TIMEOUT
            ),
            detail=(
                "The Generative Engine request "
                "timed out."
            )
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Could not connect to the "
                "Generative Engine."
            )
        )

    except APIStatusError as error:
        print(
            "Generative Engine status error:",
            error.status_code
        )

        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "The Generative Engine returned "
                f"status {error.status_code}."
            )
        )

    except Exception as error:
        print(
            "Unexpected RAG chatbot error:",
            type(error).__name__,
            str(error)
        )

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail=(
                "The database-grounded chatbot "
                "could not process the request."
            )
        )