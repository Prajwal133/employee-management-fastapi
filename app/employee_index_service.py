from sqlalchemy.orm import Session

from app.chroma_store import (
    get_employee_collection,
    reset_employee_collection,
)
from app.database import SessionLocal
from app.embedding_client import (
    create_embedding,
)
from app.models import Employee


# =========================================================
# EMPLOYEE TO SEARCHABLE DOCUMENT
# =========================================================

def employee_to_document(employee):
    """
    Convert one employee database row into searchable text.

    One employee row becomes one document because the current
    employee record is small enough and does not need chunking.
    """

    document = (
        f"Employee ID {employee.id}. "
        f"Employee name is {employee.name}. "
        f"Employee age is {employee.age} years. "
        f"Employee designation is "
        f"{employee.designation}. "
        f"Employee works in the role of "
        f"{employee.designation}. "
        f"Employee annual salary is "
        f"{employee.salary} Indian rupees."
    )

    return document


# =========================================================
# CREATE EMPLOYEE METADATA
# =========================================================

def employee_to_metadata(employee):
    """
    Create metadata stored alongside the employee vector.
    """

    metadata = {
        "employee_id": int(employee.id),
        "name": str(employee.name),
        "designation": str(
            employee.designation
        ),
        "age": int(employee.age),
        "salary": float(employee.salary),
        "source": "employee_database",
    }

    return metadata


# =========================================================
# INDEX ONE EMPLOYEE
# =========================================================

def index_employee(employee):
    """
    Create or update one employee record in Chroma.
    """

    collection = get_employee_collection()

    document = employee_to_document(employee)

    embedding = create_embedding(document)

    vector_id = f"employee-{employee.id}"

    metadata = employee_to_metadata(employee)

    collection.upsert(
        ids=[vector_id],
        embeddings=[embedding],
        documents=[document],
        metadatas=[metadata],
    )

    return vector_id


# =========================================================
# REBUILD COMPLETE EMPLOYEE INDEX
# =========================================================

def rebuild_employee_index(db):
    """
    Rebuild all employee vectors from the current TiDB rows.

    TiDB remains the source of truth.
    Chroma is recreated from TiDB.
    """

    employees = (
        db.query(Employee)
        .order_by(Employee.id)
        .all()
    )

    collection = reset_employee_collection()

    if not employees:
        print(
            "No employee records were found "
            "in the database."
        )

        return 0

    total_employees = len(employees)

    print()
    print(
        f"Preparing to index "
        f"{total_employees} employees..."
    )

    ids = []
    embeddings = []
    documents = []
    metadatas = []

    for position, employee in enumerate(
        employees,
        start=1,
    ):
        print(
            f"Embedding employee "
            f"{position}/{total_employees}: "
            f"{employee.name}"
        )

        document = employee_to_document(
            employee
        )

        embedding = create_embedding(
            document
        )

        ids.append(
            f"employee-{employee.id}"
        )

        embeddings.append(
            embedding
        )

        documents.append(
            document
        )

        metadatas.append(
            employee_to_metadata(employee)
        )

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )

    indexed_count = collection.count()

    print()
    print(
        f"Employee indexing completed. "
        f"Chroma contains "
        f"{indexed_count} records."
    )

    return indexed_count


# =========================================================
# SEARCH EMPLOYEE INDEX
# =========================================================

def search_employee_index(
    question,
    top_k=5,
):
    """
    Search Chroma using semantic similarity.

    Lower cosine distance means a closer semantic match.
    """

    if not isinstance(question, str):
        raise TypeError(
            "Question must be a string."
        )

    cleaned_question = question.strip()

    if not cleaned_question:
        raise ValueError(
            "Question cannot be empty."
        )

    if top_k <= 0:
        raise ValueError(
            "top_k must be greater than zero."
        )

    collection = get_employee_collection()

    collection_count = collection.count()

    if collection_count == 0:
        return []

    question_embedding = create_embedding(
        cleaned_question
    )

    result_count = min(
        top_k,
        collection_count,
    )

    results = collection.query(
        query_embeddings=[
            question_embedding
        ],
        n_results=result_count,
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    documents = results.get(
        "documents",
        [[]],
    )[0]

    metadatas = results.get(
        "metadatas",
        [[]],
    )[0]

    distances = results.get(
        "distances",
        [[]],
    )[0]

    matches = []

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances,
    ):
        numeric_distance = float(distance)

        similarity = 1.0 - numeric_distance

        match = {
            "employee_id":
                metadata.get("employee_id"),

            "name":
                metadata.get("name"),

            "designation":
                metadata.get("designation"),

            "document":
                document,

            "distance":
                numeric_distance,

            "similarity":
                similarity,
        }

        matches.append(match)

    return matches


# =========================================================
# RETRIEVE CURRENT EMPLOYEE CONTEXT
# =========================================================

def retrieve_employee_context(
    db,
    question,
    top_k=5,
):
    """
    Search Chroma for similar employee IDs and then retrieve
    current employee rows from TiDB.

    This prevents an outdated salary or designation stored
    in Chroma from becoming the final answer.
    """

    matches = search_employee_index(
        question=question,
        top_k=top_k,
    )

    if not matches:
        return (
            "No matching employee records "
            "were found."
        )

    employee_ids = [
        match["employee_id"]
        for match in matches
        if match.get("employee_id") is not None
    ]

    if not employee_ids:
        return (
            "No matching employee IDs "
            "were found."
        )

    employees = (
        db.query(Employee)
        .filter(
            Employee.id.in_(employee_ids)
        )
        .all()
    )

    employees_by_id = {
        employee.id: employee
        for employee in employees
    }

    context_lines = []

    for match in matches:
        employee_id = match.get(
            "employee_id"
        )

        employee = employees_by_id.get(
            employee_id
        )

        if employee is None:
            continue

        context_line = (
            f"ID: {employee.id}, "
            f"Name: {employee.name}, "
            f"Age: {employee.age}, "
            f"Designation: "
            f"{employee.designation}, "
            f"Salary: {employee.salary}, "
            f"Semantic similarity: "
            f"{match['similarity']:.4f}"
        )

        context_lines.append(
            context_line
        )

    if not context_lines:
        return (
            "No current matching employee "
            "records were found."
        )

    return "\n".join(context_lines)


# =========================================================
# DIRECT INDEXING AND SEARCH TEST
# =========================================================

def run_employee_index_test():
    """
    Rebuild the index and test semantic search.
    """

    db = SessionLocal()

    try:
        indexed_count = rebuild_employee_index(
            db
        )

        if indexed_count == 0:
            print(
                "The index is empty. Add employees "
                "before testing semantic search."
            )

            return

        test_question = (
            "Find employees who work in "
            "software development"
        )

        print()
        print(
            f"Test question: "
            f"{test_question}"
        )

        matches = search_employee_index(
            question=test_question,
            top_k=3,
        )

        if not matches:
            print(
                "No semantic matches were found."
            )

            return

        print()
        print("Top semantic matches:")

        for position, match in enumerate(
            matches,
            start=1,
        ):
            print()
            print(f"Match {position}")
            print(
                f"Employee ID: "
                f"{match['employee_id']}"
            )
            print(
                f"Name: {match['name']}"
            )
            print(
                f"Designation: "
                f"{match['designation']}"
            )
            print(
                f"Similarity: "
                f"{match['similarity']:.4f}"
            )
            print(
                f"Document: "
                f"{match['document']}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    try:
        run_employee_index_test()

    except Exception as error:
        print()
        print("Employee index test failed.")
        print(
            f"{type(error).__name__}: {error}"
        )

def upsert_employee_in_index(employee) -> None:
    """
    Create or update one employee's embedding in ChromaDB.
    """
    from app.chroma_store import get_employee_collection
    from app.embedding_client import create_embedding

    collection = get_employee_collection()
    document = (
        f"Employee ID {employee.id}. "
        f"Employee name is {employee.name}. "
        f"Employee age is {employee.age} years. "
        f"Employee designation is {employee.designation}. "
        f"Employee works in the role of {employee.designation}. "
        f"Employee annual salary is {float(employee.salary)} Indian rupees."
    )
    embedding = create_embedding(document)
    collection.upsert(
        ids=[str(employee.id)],
        embeddings=[embedding],
        documents=[document],
        metadatas=[{
            "employee_id": int(employee.id),
            "name": employee.name,
            "designation": employee.designation,
        }],
    )

def delete_employee_from_index(employee_id: int) -> None:
    """
    Remove a deleted employee from ChromaDB.
    """
    from app.chroma_store import get_employee_collection

    collection = get_employee_collection()
    collection.delete(ids=[str(employee_id)])
    
def sync_employee_to_chroma(employee) -> None:
    """
    Insert or update a single employee's embedding in ChromaDB
    after a TiDB create or update operation.
    """
    from app.chroma_store import get_employee_collection
    from app.embedding_client import create_embedding

    collection = get_employee_collection()

    document = (
        f"Employee ID {employee.id}. "
        f"Employee name is {employee.name}. "
        f"Employee age is {employee.age} years. "
        f"Employee designation is {employee.designation}. "
        f"Employee works in the role of {employee.designation}. "
        f"Employee annual salary is {float(employee.salary)} Indian rupees."
    )

    embedding = create_embedding(document)

    collection.upsert(
        ids=[str(employee.id)],
        embeddings=[embedding],
        documents=[document],
        metadatas=[
            {
                "employee_id": int(employee.id),
                "name": str(employee.name),
                "designation": str(employee.designation),
            }
        ],
    )


def remove_employee_from_chroma(employee_id: int) -> None:
    """
    Delete a single employee's embedding from ChromaDB
    after a TiDB delete operation.
    """
    from app.chroma_store import get_employee_collection

    collection = get_employee_collection()
    collection.delete(ids=[str(employee_id)])
