import os
from typing import Any, Dict, List, Optional, Sequence

from app.genai_client import client


# =========================================================
# EMBEDDING CONFIGURATION
# =========================================================

EMBEDDING_MODEL = os.getenv(
    "GENAI_EMBEDDING_MODEL",
    "text-embedding-3-small",
).strip()

_raw_dimensions = os.getenv("GENAI_EMBEDDING_DIMENSIONS", "").strip()
EMBEDDING_DIMENSIONS: Optional[int] = int(_raw_dimensions) if _raw_dimensions else None


# =========================================================
# INPUT VALIDATION
# =========================================================

def clean_embedding_text(text: str) -> str:
    """
    Validate and clean a single text value.
    """
    if not isinstance(text, str):
        raise TypeError(
            "Embedding input must be a string. "
            f"Received type: {type(text).__name__}."
        )

    cleaned_text = text.strip()

    if not cleaned_text:
        raise ValueError("Embedding input cannot be empty.")

    return cleaned_text


def clean_embedding_texts(texts: Sequence[str]) -> List[str]:
    """
    Validate and clean multiple text values.
    """
    if isinstance(texts, str):
        raise TypeError(
            "create_embeddings() expects multiple strings. "
            "Use create_embedding() for one string."
        )

    cleaned_texts: List[str] = []

    for position, text in enumerate(texts):
        try:
            cleaned_text = clean_embedding_text(text)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid embedding input at position {position}: {error}"
            ) from error

        cleaned_texts.append(cleaned_text)

    if not cleaned_texts:
        raise ValueError("At least one text value is required.")

    return cleaned_texts


# =========================================================
# RESPONSE VALIDATION
# =========================================================

def extract_embedding_from_response(response: object) -> List[float]:
    """
    Extract one numeric embedding vector from the
    OpenAI-compatible API response.
    """
    if response is None:
        raise RuntimeError("The embedding API returned no response.")

    response_data = getattr(response, "data", None)

    if not response_data:
        raise RuntimeError("The embedding API returned no embedding data.")

    first_item = response_data[0]
    embedding = getattr(first_item, "embedding", None)

    if not embedding:
        raise RuntimeError("The embedding API returned an empty vector.")

    numeric_embedding: List[float] = []

    for position, value in enumerate(embedding):
        if not isinstance(value, (int, float)):
            raise RuntimeError(
                "The embedding API returned a non-numeric "
                f"value at vector position {position}."
            )
        numeric_embedding.append(float(value))

    return numeric_embedding


# =========================================================
# CREATE ONE EMBEDDING
# =========================================================

def create_embedding(text: str) -> List[float]:
    """
    Convert one text value into one embedding vector.
    """
    cleaned_text = clean_embedding_text(text)

    request_kwargs: Dict[str, Any] = {
        "model": EMBEDDING_MODEL,
        "input": cleaned_text,
    }
    if EMBEDDING_DIMENSIONS is not None:
        request_kwargs["dimensions"] = EMBEDDING_DIMENSIONS

    try:
        response = client.embeddings.create(**request_kwargs)
    except Exception as error:
        raise RuntimeError(
            "The embedding request failed. "
            f"Model: {EMBEDDING_MODEL}. "
            f"Requested dimensions: {EMBEDDING_DIMENSIONS}. "
            f"Original error: {error}"
        ) from error

    return extract_embedding_from_response(response)


# =========================================================
# CREATE MULTIPLE EMBEDDINGS
# =========================================================

def create_embeddings(texts: Sequence[str]) -> List[List[float]]:
    """
    Convert multiple text values into embedding vectors.
    """
    cleaned_texts = clean_embedding_texts(texts)
    embeddings: List[List[float]] = []
    total_texts = len(cleaned_texts)

    for position, text in enumerate(cleaned_texts, start=1):
        print(f"Creating embedding {position}/{total_texts}...")
        embedding = create_embedding(text)
        embeddings.append(embedding)

    if not embeddings:
        raise RuntimeError("No embeddings were created.")

    expected_dimensions = len(embeddings[0])

    for position, embedding in enumerate(embeddings, start=1):
        actual_dimensions = len(embedding)
        if actual_dimensions != expected_dimensions:
            raise RuntimeError(
                "The embedding API returned inconsistent vector dimensions. "
                f"Vector 1 has {expected_dimensions} values, "
                f"but vector {position} has {actual_dimensions} values."
            )

    return embeddings


# =========================================================
# SINGLE EMBEDDING TEST
# =========================================================

def run_single_embedding_test() -> None:
    """
    Test one text using the configured embedding model.
    """
    test_text = "Software Development Engineer"

    print()
    print("Running single-text embedding test...")
    print(f"Model: {EMBEDDING_MODEL}")
    print(f"Requested dimensions: {EMBEDDING_DIMENSIONS}")
    print(f"Text: {test_text}")

    embedding = create_embedding(test_text)

    print()
    print("Single-text embedding test successful.")
    print(f"Returned dimensions: {len(embedding)}")
    print("First five vector values:")
    print(embedding[:5])


# =========================================================
# MULTIPLE EMBEDDING TEST
# =========================================================

def run_multiple_embedding_test() -> None:
    """
    Test multiple texts using one request per text.
    """
    test_texts = [
        "Software Development Engineer",
        "Application programmer working on backend systems",
        "Human Resources Manager",
    ]

    print()
    print("Running multiple-text embedding test...")

    embeddings = create_embeddings(test_texts)

    print()
    print("Multiple-text embedding test successful.")
    print(f"Input count: {len(test_texts)}")
    print(f"Vector count: {len(embeddings)}")
    print(f"Returned dimensions: {len(embeddings[0])}")

    for position, embedding in enumerate(embeddings, start=1):
        print()
        print(f"Vector {position}, first five values:")
        print(embedding[:5])


# =========================================================
# PROGRAM ENTRY POINT
# =========================================================

if __name__ == "__main__":
    try:
        run_single_embedding_test()
        run_multiple_embedding_test()
    except Exception as error:
        print()
        print("Embedding test failed.")
        print(f"{type(error).__name__}: {error}")
