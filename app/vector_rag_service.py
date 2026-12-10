import json
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.employee_index_service import search_employee_index
from app.genai_client import ask_llm_with_context
from app.models import Employee

# =========================================================
# VECTOR-RAG CONFIGURATION
# =========================================================

DEFAULT_TOP_K = 5
MINIMUM_SIMILARITY = 0.36


# =========================================================
# FILTER VECTOR SEARCH RESULTS
# =========================================================

def filter_matches(
    matches: List[Dict[str, Any]],
    minimum_similarity: float = MINIMUM_SIMILARITY,
) -> List[Dict[str, Any]]:
    """
    Remove weak semantic matches below the similarity threshold.
    """
    return [
        match
        for match in matches
        if match.get("similarity", 0.0) >= minimum_similarity
    ]


# =========================================================
# BUILD CURRENT DATABASE CONTEXT
# =========================================================

def build_current_employee_context(
    db: Session,
    matches: List[Dict[str, Any]],
) -> str:
    """
    Retrieve the current employee records from TiDB using IDs
    discovered by Chroma.
    """
    if not matches:
        return ""

    employee_ids = [
        int(match["employee_id"])
        for match in matches
        if match.get("employee_id") is not None
    ]

    if not employee_ids:
        return ""

    employees = (
        db.query(Employee)
        .filter(Employee.id.in_(employee_ids))
        .all()
    )

    employees_by_id = {int(emp.id): emp for emp in employees}
    records: List[Dict[str, Any]] = []

    for match in matches:
        emp_id = int(match["employee_id"])
        emp = employees_by_id.get(emp_id)
        if emp is None:
            continue

        records.append({
            "id": emp.id,
            "name": emp.name,
            "age": emp.age,
            "designation": emp.designation,
            "salary": emp.salary,
            "similarity": round(float(match["similarity"]), 4),
        })

    if not records:
        return ""

    return json.dumps(
        {
            "retrieval_type": "vector_rag",
            "matched_employees": records,
        },
        ensure_ascii=False,
        indent=2,
        default=str,
    )


# =========================================================
# COMPLETE VECTOR-RAG PIPELINE
# =========================================================

def answer_with_vector_rag(
    db: Session,
    question: str,
    top_k: int = DEFAULT_TOP_K,
    minimum_similarity: float = MINIMUM_SIMILARITY,
) -> Dict[str, Any]:
    """
    Execute Question -> Chroma Search -> TiDB Fetch -> Nova Lite Answer.
    """
    # To this (positional arguments):
    raw_matches = search_employee_index(question, top_k)    
    filtered_matches = filter_matches(raw_matches, minimum_similarity=minimum_similarity)

    if not filtered_matches:
        return {
            "grounded": False,
            "retrieval_type": "vector_rag",
            "match_count": 0,
            "matches": [],
            "answer": "I could not find any employees whose profiles closely match that description.",
        }

    retrieved_context = build_current_employee_context(
        db=db,
        matches=filtered_matches,
    )

    if not retrieved_context:
        return {
            "grounded": False,
            "retrieval_type": "vector_rag",
            "match_count": 0,
            "matches": [],
            "answer": "Matching employee profiles were found in Chroma, but no active records exist in TiDB.",
        }

    answer = ask_llm_with_context(
        question=question,
        retrieved_context=retrieved_context,
        temperature=0.1,
        max_tokens=1000,
    )

    return {
        "grounded": True,
        "retrieval_type": "vector_rag",
        "match_count": len(filtered_matches),
        "matches": filtered_matches,
        "answer": answer,
    }
