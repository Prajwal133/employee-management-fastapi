from typing import Any, Dict

from sqlalchemy.orm import Session

from app.vector_rag_service import (
    answer_with_vector_rag,
)


# =========================================================
# EMPLOYEE SEMANTIC AGENT
# =========================================================

def run_employee_semantic_agent(
    prompt: str,
    db: Session,
) -> Dict[str, Any]:
    """
    Handle meaning-based employee searches.

    Chroma discovers semantically relevant employee IDs.
    Current employee values are then loaded from TiDB,
    which remains the source of truth.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError(
            "Prompt cannot be empty."
        )

    vector_result = answer_with_vector_rag(
        db=db,
        question=cleaned_prompt,
        top_k=5,
        minimum_similarity=0.36,
    )

    matches = vector_result.get(
        "matches",
        [],
    )

    grounded = vector_result.get(
        "grounded",
        False,
    )

    answer = vector_result.get(
        "answer",
        (
            "I could not find matching employee "
            "profiles in the employee database."
        ),
    )

    return {
        "answer": answer,
        "grounded": grounded,
        "retrieval_type": (
            "employee_semantic_agent"
        ),
        "selected_agent": (
            "EMPLOYEE_SEMANTIC_AGENT"
        ),
        "database_changed": False,
        "executed_tools": [
            "chroma_similarity_search",
            "retrieve_current_tidb_records",
        ] if matches else [
            "chroma_similarity_search"
        ],
        "match_count": len(matches),
        "matches": matches,
    }