from app.database import SessionLocal

from app.supervisor_agent import (
    GENERAL_AGENT,
    select_specialist_agent,
)


def print_separator() -> None:
    print()
    print("=" * 60)
    print()


def test_supervisor_routing() -> None:
    """
    Test supervisor routing without modifying the current
    FastAPI /chat endpoint.

    The first tests verify routing only.

    The final test executes the general specialist.
    """

    routing_tests = [
        (
            "Add an employee named Riya, "
            "age 25, designation QA Engineer, "
            "salary 650000.",
            "EMPLOYEE_AGENT",
        ),
        (
            "Update employee 4's salary "
            "to 1400000.",
            "EMPLOYEE_AGENT",
        ),
        (
            "Remove the employee record "
            "with ID 4.",
            "EMPLOYEE_AGENT",
        ),
        (
            "What is FastAPI dependency "
            "injection?",
            "GENERAL_AGENT",
        ),
        (
            "Explain the difference between "
            "SQLAlchemy and SQL.",
            "GENERAL_AGENT",
        ),
    ]

    print_separator()
    print("SUPERVISOR ROUTING TEST")

    for number, test_case in enumerate(
        routing_tests,
        start=1,
    ):
        prompt, expected_agent = test_case

        selected_agent = (
            select_specialist_agent(
                prompt=prompt,
            )
        )

        passed = (
            selected_agent
            == expected_agent
        )

        print_separator()

        print(
            f"Test {number}: {prompt}"
        )

        print(
            f"Expected: {expected_agent}"
        )

        print(
            f"Selected: {selected_agent}"
        )

        print(
            f"Passed: {passed}"
        )

        if not passed:
            raise AssertionError(
                "Supervisor selected the "
                "wrong specialist."
            )


def test_general_specialist() -> None:
    """
    Execute only the general specialist path.

    This test does not perform an employee database write.
    """

    from app.supervisor_agent import (
        run_multi_agent_system,
    )

    db = SessionLocal()

    try:
        print_separator()
        print("GENERAL SPECIALIST TEST")

        result = run_multi_agent_system(
            prompt=(
                "What is FastAPI dependency "
                "injection?"
            ),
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

        print()
        print("Answer:")
        print(result["answer"])

        if (
            result["selected_agent"]
            != GENERAL_AGENT
        ):
            raise AssertionError(
                "The general question was not "
                "sent to GENERAL_AGENT."
            )

    finally:
        db.close()


if __name__ == "__main__":
    try:
        test_supervisor_routing()
        test_general_specialist()

        print_separator()
        print(
            "Supervisor tests completed "
            "successfully."
        )

    except Exception as error:
        print_separator()
        print(
            "Supervisor test failed."
        )

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        raise
    