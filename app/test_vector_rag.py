from app.database import SessionLocal
from app.vector_rag_service import (
    answer_with_vector_rag,
)


def print_separator():
    print()
    print("=" * 60)
    print()


def run_vector_rag_test():
    """
    Test the complete vector-RAG pipeline without modifying
    the existing FastAPI chatbot endpoint.
    """

    db = SessionLocal()

    try:
        questions = [
            (
                "Find employees working in "
                "software development roles."
            ),
            (
                "Find employees whose roles are "
                "related to testing or quality assurance."
            ),
            (
                "Find employees with "
                "leadership-oriented roles."
            ),
        ]

        for question_number, question in enumerate(
            questions,
            start=1,
        ):
            print_separator()

            print(
                f"Question {question_number}: "
                f"{question}"
            )

            result = answer_with_vector_rag(
                db=db,
                question=question,
                top_k=3,
                minimum_similarity=0.20,
            )

            print()
            print(
                f"Grounded: "
                f"{result['grounded']}"
            )

            print(
                f"Retrieval type: "
                f"{result['retrieval_type']}"
            )

            print(
                f"Match count: "
                f"{result['match_count']}"
            )

            if result["matches"]:
                print()
                print("Vector-search matches:")

                for rank, match in enumerate(
                    result["matches"],
                    start=1,
                ):
                    print()
                    print(
                        f"Match {rank}:"
                    )
                    print(
                        f"Employee ID: "
                        f"{match['employee_id']}"
                    )
                    print(
                        f"Name: "
                        f"{match['name']}"
                    )
                    print(
                        f"Designation: "
                        f"{match['designation']}"
                    )
                    print(
                        f"Similarity: "
                        f"{match['similarity']:.4f}"
                    )

            print()
            print("LLM answer:")
            print(result["answer"])

    finally:
        db.close()


if __name__ == "__main__":
    try:
        run_vector_rag_test()

    except Exception as error:
        print()
        print("Vector RAG test failed.")
        print(
            f"{type(error).__name__}: {error}"
        )