from app.agents.employee_read_agent import (
    run_employee_read_agent,
)
from app.database import SessionLocal


def run_test() -> None:
    db = SessionLocal()

    try:
        questions = [
            (
                "How many employees are "
                "above age 30?"
            ),
            (
                "Find employees with salary "
                "less than 3000000."
            ),
            (
                "What is the average salary "
                "of all employees?"
            ),
        ]

        for question_number, question in enumerate(
            questions,
            start=1,
        ):
            print()
            print("=" * 60)
            print(
                f"Question {question_number}: "
                f"{question}"
            )

            result = run_employee_read_agent(
                prompt=question,
                db=db,
            )

            print(
                "Selected agent:",
                result["selected_agent"],
            )

            print(
                "Grounded:",
                result["grounded"],
            )

            print(
                "Retrieval type:",
                result["retrieval_type"],
            )

            print()
            print("Answer:")
            print(result["answer"])

    finally:
        db.close()


if __name__ == "__main__":
    try:
        run_test()

    except Exception as error:
        print()
        print("Employee Read Agent test failed.")

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        raise