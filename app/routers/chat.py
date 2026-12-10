import json
# Add import at top of app/routers/chat.py:
from ..agent_service import run_employee_agent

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
    get_all_employees,
    get_database_statistics
)
from ..schemas import (
    ChatRequest,
    ChatResponse
)
from ..vector_rag_service import (
    answer_with_vector_rag
)


router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"]
)


def classify_user_prompt(prompt: str) -> str:
    """
    Classifies the prompt into one of four routes:
    - DATABASE_CRUD: create, add, update, edit, change salary/role, or delete an employee
    - DATABASE_EXACT: counts, averages, min/max, salary/age filters, IDs, or listing employees
    - DATABASE_SEMANTIC: searching employees by role, skills, designation, or job similarity
    - GENERAL: general knowledge questions
    """
    classifier_prompt = (
        "Classify the following user prompt into  ONE label:\n"
        "1. DATABASE_CRUD - if asking to add, create, insert, update, edit, modify, raise salary, "
        "change role, or delete/remove an employee record.\n"
        "2. DATABASE_EXACT - if asking to read counts, statistics, averages, salaries, ages, "
        "or list existing employees.\n"
        "3. DATABASE_SEMANTIC - if searching for employees by job role, skills, or designation.\n"
        "4. GENERAL - if asking general knowledge questions unrelated to the company database answer according to you knowledge. \n\n"
        f"User prompt: {prompt}\n\n"
        "Reply with ONLY one label: DATABASE_CRUD, DATABASE_EXACT, DATABASE_SEMANTIC, or GENERAL."
    )

    decision = ask_llm(
        prompt=classifier_prompt,
        temperature=0.0,
        max_tokens=15
    ).strip().upper()

    if "DATABASE_CRUD" in decision:
        return "DATABASE_CRUD"
    if "DATABASE_EXACT" in decision:
        return "DATABASE_EXACT"
    if "DATABASE_SEMANTIC" in decision:
        return "DATABASE_SEMANTIC"
    return "GENERAL"


@router.post(
    "",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Routes questions across three paths:
    1. Exact employee metrics/filters -> TiDB context + Nova Lite
    2. Semantic employee/role search -> Chroma Vector RAG + TiDB
    3. General knowledge questions -> Normal LLM
    """

    try:
        route = (
            classify_user_prompt(request.prompt)
            if request.use_database
            else "GENERAL"
        )

        # 0. Agentic CRUD action (Create / Update / Delete) -> Tool Calling + TiDB + Chroma
        if route == "DATABASE_CRUD":
            agent_result = run_employee_agent(
                prompt=request.prompt,
                db=db
            )

            return ChatResponse(
                success=True,
                answer=agent_result["answer"],
                model=MODEL,
                grounded=agent_result["grounded"],
                retrieval_type=agent_result["retrieval_type"]
            )

        # 1. Exact / analytical / filter question -> TiDB context + Nova Lite
        if route == "DATABASE_EXACT":
            retrieved_context = {
                "retrieval_type": "full_database_context",
                "statistics": get_database_statistics(db),
                "employees": get_all_employees(db),
            }

            context_json = json.dumps(
                retrieved_context,
                ensure_ascii=False,
                indent=2,
                default=str
            )

            grounded_prompt = (
                f"{request.prompt}\n\n"
                "Strict instructions:\n"
                "1. Double-check all numeric conditions (such as age > 26) and exclude records that do not strictly satisfy the condition.\n"
                "2. Always display each employee's actual 'name' value (never write 'Employee Name').\n"
                "3. NEVER use Markdown tables (no '|' pipe characters). Format multiple employees as clean bullet points like:\n"
                "- **Name** (ID: 3) — Age: 27, Designation: QA Engineer, Salary: ₹5,50,000"
            )

            answer = ask_llm_with_context(
                question=grounded_prompt,
                retrieved_context=context_json,
                temperature=0.1,
                max_tokens=1000
            )

            return ChatResponse(
                success=True,
                answer=answer,
                model=MODEL,
                grounded=True,
                retrieval_type="full_database_context"
            )

        # 2. Meaning-based employee question -> Chroma Vector RAG + live TiDB records
        if route == "DATABASE_SEMANTIC":
            vector_result = answer_with_vector_rag(
                db=db,
                question=request.prompt,
                top_k=5,
                minimum_similarity=0.36
            )

            if vector_result["grounded"]:
                return ChatResponse(
                    success=True,
                    answer=vector_result["answer"],
                    model=MODEL,
                    grounded=True,
                    retrieval_type=vector_result["retrieval_type"]
                )

        # 3. General question (or fallback if no employee profile matched) -> Normal LLM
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
