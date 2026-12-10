from fastapi import APIRouter, HTTPException, status
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError
)

from ..genai_client import MODEL, ask_llm
from ..schemas import ChatRequest, ChatResponse


router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"]
)


@router.post(
    "",
    response_model=ChatResponse
)
def chat(request: ChatRequest):
    """
    Accepts a user prompt and returns an answer from
    Capgemini Generative Engine.
    """

    try:
        answer = ask_llm(
            prompt=request.prompt,
            temperature=0.2,
            max_tokens=800
        )

        return ChatResponse(
            success=True,
            answer=answer,
            model=MODEL
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "The Generative Engine rejected the API key. "
                "Check GENAI_API_KEY."
            )
        )

    except PermissionDeniedError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Access to the selected model was denied. "
                "Check the approved model and API Passport permissions."
            )
        )

    except RateLimitError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The Generative Engine rate limit was reached. "
                "Please try again shortly."
            )
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="The Generative Engine request timed out."
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Could not connect to the Generative Engine. "
                "Check network, VPN and gateway availability."
            )
        )

    except APIStatusError as error:
        print(
            "Generative Engine status error:",
            error.status_code
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "The Generative Engine returned an error "
                f"with status {error.status_code}."
            )
        )

    except Exception as error:
        print(
            "Unexpected chatbot error:",
            type(error).__name__
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The chatbot could not process the request."
        )