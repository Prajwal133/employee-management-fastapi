from app.agents.supervisor import (
    EMPLOYEE_READ_AGENT,
    EMPLOYEE_WRITE_AGENT,
    GENERAL_AGENT,
    run_multi_agent_system,
    select_specialist_agent,
)
from app.database import SessionLocal


def print_separator() -> None:
    print()
    print("=" * 60)
    print()


def test_supervisor_routing() -> None:
    """
    Test routing only.

    These tests do not execute employee tools and therefore
    do not change the database.
    """

    routing_tests = [
        (
            "List all employees.",
            EMPLOYEE_READ_AGENT,
        ),
        (
            "Get employee 4.",
            EMPLOYEE_READ_AGENT,
        ),
        (
            "How many employees are above age 30?",
            EMPLOYEE_READ_AGENT,
        ),
        (
            "Find employees with salary below 1000000.",
            EMPLOYEE_READ_AGENT,
        ),
        (
            "What is the average employee salary?",
            EMPLOYEE_READ_AGENT,
        ),
        (
            "Create an employee named Riya, age 25, "
            "designation QA Engineer, salary 650000.",
            EMPLOYEE_WRITE_AGENT,
        ),
        (
            "Update employee 4's salary to 1400000.",
            EMPLOYEE_WRITE_AGENT,
        ),
        (
            "Remove the employee record with ID 4.",
            EMPLOYEE_WRITE_AGENT,
        ),
        (
            "Remove employees with salary below 500000.",
            EMPLOYEE_WRITE_AGENT,
        ),
        (
            "What is FastAPI dependency injection?",
            GENERAL_AGENT,
        ),
        (
            "Explain single-agent and multi-agent systems.",
            GENERAL_AGENT,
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
                "Supervisor selected the wrong "
                f"agent for: {prompt}"
            )


def test_read_specialist() -> None:
    """
    Execute one safe read-only multi-agent request.
    """

    db = SessionLocal()

    try:
        print_separator()
        print("READ SPECIALIST TEST")

        result = run_multi_agent_system(
            prompt=(
                "How many employees are "
                "above age 30?"
            ),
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

        if (
            result["selected_agent"]
            != EMPLOYEE_READ_AGENT
        ):
            raise AssertionError(
                "The read question was not "
                "sent to EMPLOYEE_READ_AGENT."
            )

        if not result["grounded"]:
            raise AssertionError(
                "The read answer was not "
                "grounded in employee data."
            )

    finally:
        db.close()


def test_general_specialist() -> None:
    """
    Execute one general multi-agent request.
    """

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
        test_read_specialist()
        test_general_specialist()

        print_separator()
        print(
            "All supervisor tests completed "
            "successfully."
        )

    except Exception as error:
        print_separator()
        print("Supervisor test failed.")

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        raise
    