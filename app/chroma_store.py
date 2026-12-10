from pathlib import Path

import chromadb


# =========================================================
# CHROMA CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CHROMA_DATA_DIRECTORY = (
    BASE_DIR / "chroma_data"
)

EMPLOYEE_COLLECTION_NAME = (
    "employee_profiles"
)


# =========================================================
# CHROMA CLIENT
# =========================================================

def get_chroma_client():
    """
    Return a persistent local Chroma client.

    Chroma files are stored in:

    employee_management/chroma_data/
    """

    CHROMA_DATA_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    client = chromadb.PersistentClient(
        path=str(CHROMA_DATA_DIRECTORY)
    )

    return client


# =========================================================
# EMPLOYEE COLLECTION
# =========================================================

def get_employee_collection():
    """
    Return the employee vector collection.

    Cosine distance is used:

    Smaller distance means greater similarity.
    """

    client = get_chroma_client()

    collection = client.get_or_create_collection(
        name=EMPLOYEE_COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine",
        },
    )

    return collection


# =========================================================
# COLLECTION COUNT
# =========================================================

def get_employee_collection_count():
    """
    Return the number of employee vectors in Chroma.
    """

    collection = get_employee_collection()

    return collection.count()


# =========================================================
# RESET COLLECTION
# =========================================================

def reset_employee_collection():
    """
    Delete and recreate the employee collection.

    Use this before rebuilding the complete index from TiDB.
    """

    client = get_chroma_client()

    collection_names = []

    for collection in client.list_collections():
        collection_name = getattr(
            collection,
            "name",
            str(collection),
        )

        collection_names.append(
            collection_name
        )

    if (
        EMPLOYEE_COLLECTION_NAME
        in collection_names
    ):
        client.delete_collection(
            name=EMPLOYEE_COLLECTION_NAME
        )

    collection = client.get_or_create_collection(
        name=EMPLOYEE_COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine",
        },
    )

    return collection


# =========================================================
# DELETE ONE EMPLOYEE VECTOR
# =========================================================

def delete_employee_vector(employee_id):
    """
    Delete one employee vector using the employee ID.
    """

    collection = get_employee_collection()

    vector_id = f"employee-{employee_id}"

    collection.delete(
        ids=[vector_id]
    )


# =========================================================
# DIRECT TEST
# =========================================================

def run_chroma_test():
    """
    Confirm that local persistent Chroma is working.
    """

    collection = get_employee_collection()

    print()
    print("Chroma connection successful.")
    print(
        f"Storage directory: "
        f"{CHROMA_DATA_DIRECTORY}"
    )
    print(
        f"Collection: "
        f"{EMPLOYEE_COLLECTION_NAME}"
    )
    print(
        f"Current records: "
        f"{collection.count()}"
    )


if __name__ == "__main__":
    try:
        run_chroma_test()

    except Exception as error:
        print()
        print("Chroma connection failed.")
        print(
            f"{type(error).__name__}: {error}"
        )
        