from app.agents.employee_write_agent import (
    run_employee_write_agent,
)
from app.database import SessionLocal


def run_test() -> None:
    """
    Test only employee creation.

    This test creates one disposable employee record.
    It does not update or remove existing records.
    """

    db = SessionLocal()

    try:
        prompt = (
            "Create an employee named "
            "Multi Agent Test User, age 25, "
            "designation Test Engineer, "
            "salary 500000."
        )

        print()
        print("=" * 60)
        print("EMPLOYEE WRITE AGENT TEST")
        print("=" * 60)

        print()
        print("Prompt:")
        print(prompt)

        result = run_employee_write_agent(
            prompt=prompt,
            db=db,
        )

        print()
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

        print(
            "Database changed:",
            result["database_changed"],
        )

        print(
            "Executed tools:",
            result["executed_tools"],
        )

        print()
        print("Answer:")
        print(result["answer"])

        if (
            result["selected_agent"]
            != "EMPLOYEE_WRITE_AGENT"
        ):
            raise AssertionError(
                "Incorrect specialist agent."
            )

        if (
            "create_employee_record"
            not in result["executed_tools"]
        ):
            raise AssertionError(
                "The create employee tool "
                "was not executed."
            )

        if not result["database_changed"]:
            raise AssertionError(
                "The result did not report "
                "a database change."
            )

    finally:
        db.close()


if __name__ == "__main__":
    try:
        run_test()

        print()
        print(
            "Employee Write Agent test "
            "completed successfully."
        )

    except Exception as error:
        print()
        print(
            "Employee Write Agent test failed."
        )

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        raise