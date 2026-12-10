import re
from collections import Counter
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Employee


# Prevent an excessive number of rows from being sent to the LLM.
MAX_CONTEXT_ROWS = 50


def employee_to_dictionary(
    employee: Employee
) -> dict[str, Any]:
    """
    Converts a SQLAlchemy Employee object into a safe
    dictionary for LLM context.

    Database credentials and internal SQLAlchemy information
    are never included.
    """

    return {
        "id": employee.id,
        "name": employee.name,
        "age": employee.age,
        "designation": employee.designation,
        "salary": employee.salary
    }


def get_database_statistics(
    db: Session
) -> dict[str, Any]:
    """
    Returns overall employee and salary statistics.
    """

    statement = select(
        func.count(Employee.id),
        func.min(Employee.salary),
        func.max(Employee.salary),
        func.avg(Employee.salary)
    )

    result = db.execute(statement).one()

    total_employees = result[0] or 0
    minimum_salary = result[1] or 0
    maximum_salary = result[2] or 0
    average_salary = result[3] or 0

    return {
        "total_employees": total_employees,
        "minimum_salary": round(
            float(minimum_salary),
            2
        ),
        "maximum_salary": round(
            float(maximum_salary),
            2
        ),
        "average_salary": round(
            float(average_salary),
            2
        )
    }


def get_all_employees(
    db: Session
) -> list[dict[str, Any]]:
    """
    Retrieves a bounded list of employees.
    """

    statement = (
        select(Employee)
        .order_by(Employee.id)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_employee_by_id(
    db: Session,
    employee_id: int
) -> dict[str, Any] | None:
    """
    Retrieves one employee using the primary key.
    """

    employee = db.get(
        Employee,
        employee_id
    )

    if employee is None:
        return None

    return employee_to_dictionary(
        employee
    )


def search_employees_by_name(
    db: Session,
    name: str
) -> list[dict[str, Any]]:
    """
    Searches employee names using case-insensitive
    partial matching.
    """

    statement = (
        select(Employee)
        .where(
            Employee.name.ilike(
                f"%{name}%"
            )
        )
        .order_by(Employee.name)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_employees_by_designation(
    db: Session,
    designation: str
) -> list[dict[str, Any]]:
    """
    Filters employees by a case-insensitive designation.
    """

    statement = (
        select(Employee)
        .where(
            func.lower(
                Employee.designation
            )
            == designation.lower()
        )
        .order_by(Employee.name)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_employees_by_salary_range(
    db: Session,
    minimum_salary: float,
    maximum_salary: float
) -> list[dict[str, Any]]:
    """
    Retrieves employees whose salaries fall inside
    the requested inclusive range.
    """

    statement = (
        select(Employee)
        .where(
            Employee.salary.between(
                minimum_salary,
                maximum_salary
            )
        )
        .order_by(Employee.salary)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_highest_paid_employees(
    db: Session
) -> list[dict[str, Any]]:
    """
    Retrieves all employees tied for highest salary.
    """

    highest_salary = db.scalar(
        select(
            func.max(Employee.salary)
        )
    )

    if highest_salary is None:
        return []

    statement = (
        select(Employee)
        .where(
            Employee.salary
            == highest_salary
        )
        .order_by(Employee.name)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_lowest_paid_employees(
    db: Session
) -> list[dict[str, Any]]:
    """
    Retrieves all employees tied for lowest salary.
    """

    lowest_salary = db.scalar(
        select(
            func.min(Employee.salary)
        )
    )

    if lowest_salary is None:
        return []

    statement = (
        select(Employee)
        .where(
            Employee.salary
            == lowest_salary
        )
        .order_by(Employee.name)
        .limit(MAX_CONTEXT_ROWS)
    )

    employees = db.scalars(
        statement
    ).all()

    return [
        employee_to_dictionary(employee)
        for employee in employees
    ]


def get_designation_summary(
    db: Session
) -> list[dict[str, Any]]:
    """
    Returns employee count and average salary grouped
    by designation.
    """

    statement = (
        select(
            Employee.designation,
            func.count(Employee.id),
            func.avg(Employee.salary)
        )
        .group_by(Employee.designation)
        .order_by(Employee.designation)
    )

    rows = db.execute(
        statement
    ).all()

    return [
        {
            "designation": row[0],
            "employee_count": row[1],
            "average_salary": round(
                float(row[2] or 0),
                2
            )
        }
        for row in rows
    ]


def extract_employee_id(
    question: str
) -> int | None:
    """
    Extracts an employee ID from common question forms.

    Examples:
    - employee id 4
    - employee 4
    - id: 4
    """

    patterns = [
        r"employee\s+id\s*[:#-]?\s*(\d+)",
        r"\bid\s*[:#-]?\s*(\d+)",
        r"employee\s+#?\s*(\d+)"
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            question,
            flags=re.IGNORECASE
        )

        if match:
            return int(
                match.group(1)
            )

    return None


def extract_salary_range(
    question: str
) -> tuple[float, float] | None:
    """
    Extracts a salary range from common forms.

    Examples:
    - between 500000 and 900000
    - from 500000 to 900000
    """

    patterns = [
        (
            r"between\s+"
            r"([\d,]+(?:\.\d+)?)"
            r"\s+and\s+"
            r"([\d,]+(?:\.\d+)?)"
        ),
        (
            r"from\s+"
            r"([\d,]+(?:\.\d+)?)"
            r"\s+to\s+"
            r"([\d,]+(?:\.\d+)?)"
        )
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            question,
            flags=re.IGNORECASE
        )

        if match:
            minimum = float(
                match.group(1).replace(
                    ",",
                    ""
                )
            )

            maximum = float(
                match.group(2).replace(
                    ",",
                    ""
                )
            )

            if minimum <= maximum:
                return (
                    minimum,
                    maximum
                )

    return None


def find_known_designation(
    db: Session,
    question: str
) -> str | None:
    """
    Compares the question with designations that actually
    exist in the database.

    This is safer and more accurate than hardcoding a list
    such as QA Engineer, Developer, or Manager.
    """

    existing_designations = db.scalars(
        select(
            Employee.designation
        )
        .distinct()
    ).all()

    normalized_question = (
        question
        .strip()
        .lower()
    )

    # Longest first avoids matching a shorter designation
    # inside a longer designation.
    sorted_designations = sorted(
        existing_designations,
        key=len,
        reverse=True
    )

    for designation in sorted_designations:
        if (
            designation.lower()
            in normalized_question
        ):
            return designation

    return None


def extract_name_search(
    question: str
) -> str | None:
    """
    Extracts a name from supported question forms.

    Examples:
    - find employee named Rahul
    - search name Amit
    - employee called Sneha Sharma
    """

    patterns = [
        r"(?:named|called)\s+([a-zA-Z ]+)",
        r"search\s+(?:for\s+)?(?:name\s+)?([a-zA-Z ]+)",
        r"find\s+(?:employee\s+)?([a-zA-Z ]+)"
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            question,
            flags=re.IGNORECASE
        )

        if match:
            extracted_name = (
                match.group(1)
                .strip()
            )

            # Remove trailing intent words.
            extracted_name = re.sub(
                (
                    r"\s+(employee|employees|"
                    r"details|record|records)$"
                ),
                "",
                extracted_name,
                flags=re.IGNORECASE
            )

            if extracted_name:
                return extracted_name

    return None


def retrieve_employee_context(
    question: str,
    db: Session
) -> dict[str, Any]:
    """
    Main structured-data retrieval function.

    It selects one approved read-only retrieval operation
    based on the user's question.
    """

    normalized_question = (
        question
        .strip()
        .lower()
    )

    employee_id = extract_employee_id(
        question
    )

    if employee_id is not None:
        employee = get_employee_by_id(
            db,
            employee_id
        )

        return {
            "retrieval_type": "employee_by_id",
            "requested_employee_id": employee_id,
            "employee": employee,
            "record_found": employee is not None
        }

    salary_range = extract_salary_range(
        question
    )

    if salary_range is not None:
        minimum_salary = salary_range[0]
        maximum_salary = salary_range[1]

        employees = (
            get_employees_by_salary_range(
                db,
                minimum_salary,
                maximum_salary
            )
        )

        return {
            "retrieval_type": "salary_range",
            "minimum_salary": minimum_salary,
            "maximum_salary": maximum_salary,
            "matching_count": len(employees),
            "employees": employees
        }

    if any(
        phrase in normalized_question
        for phrase in [
            "highest salary",
            "highest paid",
            "maximum salary",
            "max salary",
            "top paid",
            "top salary"
        ]
    ):
        employees = (
            get_highest_paid_employees(
                db
            )
        )

        return {
            "retrieval_type": "highest_paid",
            "matching_count": len(employees),
            "employees": employees
        }

    if any(
        phrase in normalized_question
        for phrase in [
            "lowest salary",
            "lowest paid",
            "minimum salary",
            "min salary"
        ]
    ):
        employees = (
            get_lowest_paid_employees(
                db
            )
        )

        return {
            "retrieval_type": "lowest_paid",
            "matching_count": len(employees),
            "employees": employees
        }

    if any(
        phrase in normalized_question
        for phrase in [
            "by designation",
            "designation summary",
            "designation wise",
            "designation-wise",
            "workforce summary"
        ]
    ):
        summary = get_designation_summary(
            db
        )

        return {
            "retrieval_type": "designation_summary",
            "groups": summary
        }

    designation = find_known_designation(
        db,
        question
    )

    if designation is not None:
        employees = (
            get_employees_by_designation(
                db,
                designation
            )
        )

        return {
            "retrieval_type": "designation_filter",
            "designation": designation,
            "matching_count": len(employees),
            "employees": employees
        }

    if any(
        phrase in normalized_question
        for phrase in [
            "how many employees",
            "employee count",
            "number of employees",
            "total employees",
            "average salary",
            "salary statistics",
            "salary summary",
            "minimum salary",
            "maximum salary"
        ]
    ):
        statistics = get_database_statistics(
            db
        )

        return {
            "retrieval_type": "database_statistics",
            "statistics": statistics
        }

    name = extract_name_search(
        question
    )

    if name is not None:
        employees = (
            search_employees_by_name(
                db,
                name
            )
        )

        return {
            "retrieval_type": "name_search",
            "searched_name": name,
            "matching_count": len(employees),
            "employees": employees
        }

    if any(
        phrase in normalized_question
        for phrase in [
            "show all employees",
            "list all employees",
            "all employee records",
            "employee list",
            "list employees"
        ]
    ):
        employees = get_all_employees(
            db
        )

        return {
            "retrieval_type": "all_employees",
            "returned_count": len(employees),
            "maximum_rows": MAX_CONTEXT_ROWS,
            "employees": employees
        }

    # Safe default:
    # provide an aggregate overview instead of sending every row.
    statistics = get_database_statistics(
        db
    )

    return {
        "retrieval_type": "general_database_overview",
        "statistics": statistics,
        "note": (
            "No specific employee retrieval intent "
            "was detected."
        )
    }