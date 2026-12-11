import json
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.employee_index_service import (
    remove_employee_from_chroma,
    sync_employee_to_chroma,
)
from app.models import Employee


# =========================================================
# VALIDATION CONFIGURATION
# =========================================================

MINIMUM_EMPLOYEE_AGE = 18
MAXIMUM_EMPLOYEE_AGE = 100
MINIMUM_SALARY = 1

ALLOWED_EMPLOYEE_TOOLS = {
    "list_all_employees",
    "create_employee_record",
    "bulk_create_employee_records",
    "update_employee_record",
    "remove_employee_record",
}


# =========================================================
# TOOL SCHEMAS EXPOSED TO THE MODEL
# =========================================================

ALL_EMPLOYEE_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "list_all_employees",
            "description": (
                "Retrieve all current employee records from "
                "the HR database. Use this tool when numeric "
                "employee IDs must be discovered from names, "
                "ages, roles, salaries, or other conditions."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_employee_record",
            "description": (
                "Create one employee record in TiDB and then "
                "synchronize the employee with ChromaDB."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": (
                            "Full name of the employee."
                        ),
                    },
                    "age": {
                        "type": "integer",
                        "minimum": MINIMUM_EMPLOYEE_AGE,
                        "maximum": MAXIMUM_EMPLOYEE_AGE,
                        "description": (
                            "Employee age from 18 to 100."
                        ),
                    },
                    "designation": {
                        "type": "string",
                        "description": (
                            "Employee job title or role."
                        ),
                    },
                    "salary": {
                        "type": "number",
                        "exclusiveMinimum": 0,
                        "description": (
                            "Positive annual salary in INR."
                        ),
                    },
                },
                "required": [
                    "name",
                    "age",
                    "designation",
                    "salary",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bulk_create_employee_records",
            "description": (
                "Create multiple employee records in TiDB "
                "and synchronize each employee with ChromaDB."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "employees": {
                        "type": "array",
                        "description": (
                            "Employee records to create."
                        ),
                        "minItems": 1,
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {
                                    "type": "string",
                                },
                                "age": {
                                    "type": "integer",
                                    "minimum": (
                                        MINIMUM_EMPLOYEE_AGE
                                    ),
                                    "maximum": (
                                        MAXIMUM_EMPLOYEE_AGE
                                    ),
                                },
                                "designation": {
                                    "type": "string",
                                },
                                "salary": {
                                    "type": "number",
                                    "exclusiveMinimum": 0,
                                },
                            },
                            "required": [
                                "name",
                                "age",
                                "designation",
                                "salary",
                            ],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": [
                    "employees",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_employee_record",
            "description": (
                "Update one or more fields of an existing "
                "employee using the numeric employee ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {
                        "type": "integer",
                        "minimum": 1,
                        "description": (
                            "Numeric employee database ID."
                        ),
                    },
                    "name": {
                        "type": "string",
                        "description": (
                            "Updated employee name."
                        ),
                    },
                    "age": {
                        "type": "integer",
                        "minimum": MINIMUM_EMPLOYEE_AGE,
                        "maximum": MAXIMUM_EMPLOYEE_AGE,
                        "description": (
                            "Updated employee age."
                        ),
                    },
                    "designation": {
                        "type": "string",
                        "description": (
                            "Updated employee designation."
                        ),
                    },
                    "salary": {
                        "type": "number",
                        "exclusiveMinimum": 0,
                        "description": (
                            "Updated annual salary in INR."
                        ),
                    },
                },
                "required": [
                    "employee_id",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remove_employee_record",
            "description": (
                "Permanently remove one employee record "
                "using the numeric employee ID. Use only "
                "when the user has clearly requested removal."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {
                        "type": "integer",
                        "minimum": 1,
                        "description": (
                            "Numeric ID of the employee record."
                        ),
                    },
                },
                "required": [
                    "employee_id",
                ],
                "additionalProperties": False,
            },
        },
    },
]

# =========================================================
# 2. AGENT TOOL PERMISSIONS
# =========================================================

READ_ALLOWED_TOOLS = {
    "list_all_employees",
}


WRITE_ALLOWED_TOOLS = {
    "list_all_employees",
    "create_employee_record",
    "bulk_create_employee_records",
    "update_employee_record",
    "remove_employee_record",
}

def filter_tool_schemas(
    allowed_tools: set[str],
) -> list[Dict[str, Any]]:
    """
    Return only schemas permitted for a specialist agent.
    """

    return [
        tool_schema
        for tool_schema in ALL_EMPLOYEE_TOOLS_SCHEMA
        if (
            tool_schema
            .get("function", {})
            .get("name")
            in allowed_tools
        )
    ]


EMPLOYEE_READ_TOOLS_SCHEMA = filter_tool_schemas(
    READ_ALLOWED_TOOLS
)


EMPLOYEE_WRITE_TOOLS_SCHEMA = filter_tool_schemas(
    WRITE_ALLOWED_TOOLS
)
# =========================================================
# VALIDATION HELPERS
# =========================================================

def validate_non_empty_text(
    value: Any,
    field_name: str,
) -> str:
    """
    Convert a value to text and reject empty strings.
    """

    cleaned_value = str(value).strip()

    if not cleaned_value:
        raise ValueError(
            f"{field_name} cannot be empty."
        )

    return cleaned_value


def validate_age(value: Any) -> int:
    """
    Convert and validate employee age.
    """

    age = int(value)

    if (
        age < MINIMUM_EMPLOYEE_AGE
        or age > MAXIMUM_EMPLOYEE_AGE
    ):
        raise ValueError(
            "Employee age must be between "
            f"{MINIMUM_EMPLOYEE_AGE} and "
            f"{MAXIMUM_EMPLOYEE_AGE}."
        )

    return age


def validate_salary(value: Any) -> float:
    """
    Convert and validate annual salary.
    """

    salary = float(value)

    if salary < MINIMUM_SALARY:
        raise ValueError(
            "Employee salary must be greater than zero."
        )

    return salary


def serialize_employee(
    employee: Employee,
) -> Dict[str, Any]:
    """
    Convert an Employee model into JSON-safe data.
    """

    return {
        "id": int(employee.id),
        "name": employee.name,
        "age": int(employee.age),
        "designation": employee.designation,
        "salary": float(employee.salary),
    }


def create_json_result(
    **values: Any,
) -> str:
    """
    Return a consistent JSON string for the model.
    """

    return json.dumps(
        values,
        ensure_ascii=False,
        default=str,
    )


# =========================================================
# TOOL DISPATCHER AND CRUD IMPLEMENTATIONS
# =========================================================

def execute_employee_tool(
    tool_name: str,
    arguments: Dict[str, Any],
    db: Session,
    allowed_tools: set[str] | None = None,
    destructive_action_confirmed: bool = False,
) -> str:
    """
    Execute one approved employee tool.

    TiDB is the source of truth. ChromaDB is synchronized
    after successful TiDB create, update and remove actions.
    """

    effective_allowed_tools = (
        allowed_tools
        if allowed_tools is not None
        else WRITE_ALLOWED_TOOLS
    )

    if tool_name not in effective_allowed_tools:
        return json.dumps({
            "status": "error",
            "message": (
                "This specialist agent is not authorized "
                f"to execute the tool: {tool_name}"
            ),
        })
    if (
        tool_name == "remove_employee_record"
        and not destructive_action_confirmed
    ):
        return json.dumps({
            "status": "confirmation_required",
            "message": (
                "Employee removal was blocked because "
                "the user did not provide the required "
                "confirmation command."
            ),
        })
    if tool_name not in ALLOWED_EMPLOYEE_TOOLS:
        return create_json_result(
            status="error",
            message="Unsupported employee tool.",
        )

    if not isinstance(arguments, dict):
        return create_json_result(
            status="error",
            message="Tool arguments must be a JSON object.",
        )
        effective_allowed_tools = (
        allowed_tools
        if allowed_tools is not None
        else WRITE_ALLOWED_TOOLS
    )

   
    try:
        # -------------------------------------------------
        # LIST ALL EMPLOYEES
        # -------------------------------------------------

        if tool_name == "list_all_employees":
            employees = (
                db.query(Employee)
                .order_by(Employee.id)
                .all()
            )

            records = [
                serialize_employee(employee)
                for employee in employees
            ]

            return create_json_result(
                status="success",
                action="listed",
                count=len(records),
                records=records,
            )

        # -------------------------------------------------
        # CREATE ONE EMPLOYEE
        # -------------------------------------------------

        if tool_name == "create_employee_record":
            name = validate_non_empty_text(
                arguments.get("name", ""),
                "Employee name",
            )

            age = validate_age(
                arguments.get("age")
            )

            designation = validate_non_empty_text(
                arguments.get("designation", ""),
                "Employee designation",
            )

            salary = validate_salary(
                arguments.get("salary")
            )

            new_employee = Employee(
                name=name,
                age=age,
                designation=designation,
                salary=salary,
            )

            db.add(new_employee)
            db.commit()
            db.refresh(new_employee)

            chroma_synced = True
            sync_warning = None

            try:
                sync_employee_to_chroma(
                    new_employee
                )

            except Exception as sync_error:
                chroma_synced = False
                sync_warning = (
                    "Employee was created in TiDB, but "
                    "ChromaDB synchronization failed."
                )

                print(
                    "Chroma sync warning on create:",
                    type(sync_error).__name__,
                    str(sync_error),
                )

            return create_json_result(
                status="success",
                action="created",
                database_synced=True,
                vector_index_synced=chroma_synced,
                warning=sync_warning,
                record=serialize_employee(
                    new_employee
                ),
            )

        # -------------------------------------------------
        # BULK CREATE EMPLOYEES
        # -------------------------------------------------

        if tool_name == "bulk_create_employee_records":
            employee_items = arguments.get(
                "employees",
                [],
            )

            if not isinstance(
                employee_items,
                list,
            ):
                return create_json_result(
                    status="error",
                    message=(
                        "The employees value must be "
                        "a JSON array."
                    ),
                )

            if not employee_items:
                return create_json_result(
                    status="error",
                    message=(
                        "At least one employee record "
                        "must be provided."
                    ),
                )

            created_employees = []

            for index, item in enumerate(
                employee_items,
                start=1,
            ):
                if not isinstance(item, dict):
                    raise ValueError(
                        "Employee item "
                        f"{index} must be an object."
                    )

                employee = Employee(
                    name=validate_non_empty_text(
                        item.get("name", ""),
                        f"Employee {index} name",
                    ),
                    age=validate_age(
                        item.get("age")
                    ),
                    designation=(
                        validate_non_empty_text(
                            item.get(
                                "designation",
                                "",
                            ),
                            (
                                f"Employee {index} "
                                "designation"
                            ),
                        )
                    ),
                    salary=validate_salary(
                        item.get("salary")
                    ),
                )

                db.add(employee)
                created_employees.append(
                    employee
                )

            db.commit()

            records = []
            chroma_failures = []

            for employee in created_employees:
                db.refresh(employee)

                records.append(
                    serialize_employee(employee)
                )

                try:
                    sync_employee_to_chroma(
                        employee
                    )

                except Exception as sync_error:
                    chroma_failures.append(
                        int(employee.id)
                    )

                    print(
                        "Chroma bulk sync warning for ID",
                        employee.id,
                        type(sync_error).__name__,
                        str(sync_error),
                    )

            return create_json_result(
                status="success",
                action="bulk_created",
                database_synced=True,
                vector_index_synced=(
                    len(chroma_failures) == 0
                ),
                chroma_failed_employee_ids=(
                    chroma_failures
                ),
                count=len(records),
                records=records,
            )

        # -------------------------------------------------
        # UPDATE EMPLOYEE
        # -------------------------------------------------

        if tool_name == "update_employee_record":
            employee_id = int(
                arguments.get("employee_id")
            )

            if employee_id < 1:
                raise ValueError(
                    "Employee ID must be greater than zero."
                )

            employee = db.get(
                Employee,
                employee_id,
            )

            if employee is None:
                return create_json_result(
                    status="not_found",
                    message=(
                        "No employee exists with ID "
                        f"{employee_id}."
                    ),
                )

            update_fields = {
                "name",
                "age",
                "designation",
                "salary",
            }

            supplied_fields = (
                update_fields.intersection(
                    arguments.keys()
                )
            )

            if not supplied_fields:
                return create_json_result(
                    status="error",
                    message=(
                        "Provide at least one field to "
                        "update: name, age, designation "
                        "or salary."
                    ),
                )

            changed_fields = []

            if "name" in supplied_fields:
                employee.name = (
                    validate_non_empty_text(
                        arguments["name"],
                        "Employee name",
                    )
                )

                changed_fields.append("name")

            if "age" in supplied_fields:
                employee.age = validate_age(
                    arguments["age"]
                )

                changed_fields.append("age")

            if "designation" in supplied_fields:
                employee.designation = (
                    validate_non_empty_text(
                        arguments["designation"],
                        "Employee designation",
                    )
                )

                changed_fields.append(
                    "designation"
                )

            if "salary" in supplied_fields:
                employee.salary = validate_salary(
                    arguments["salary"]
                )

                changed_fields.append("salary")

            db.commit()
            db.refresh(employee)

            chroma_synced = True
            sync_warning = None

            try:
                sync_employee_to_chroma(
                    employee
                )

            except Exception as sync_error:
                chroma_synced = False
                sync_warning = (
                    "Employee was updated in TiDB, but "
                    "ChromaDB synchronization failed."
                )

                print(
                    "Chroma sync warning on update:",
                    type(sync_error).__name__,
                    str(sync_error),
                )

            return create_json_result(
                status="success",
                action="updated",
                database_synced=True,
                vector_index_synced=chroma_synced,
                warning=sync_warning,
                changed_fields=changed_fields,
                record=serialize_employee(
                    employee
                ),
            )

        # -------------------------------------------------
        # REMOVE EMPLOYEE
        # -------------------------------------------------

        if tool_name == "remove_employee_record":
            employee_id = int(
                arguments.get("employee_id")
            )

            if employee_id < 1:
                raise ValueError(
                    "Employee ID must be greater than zero."
                )

            employee = db.get(
                Employee,
                employee_id,
            )

            if employee is None:
                return create_json_result(
                    status="not_found",
                    message=(
                        "No employee exists with ID "
                        f"{employee_id}."
                    ),
                )

            removed_record = (
                serialize_employee(employee)
            )

            db.delete(employee)
            db.commit()

            chroma_synced = True
            sync_warning = None

            try:
                remove_employee_from_chroma(
                    employee_id
                )

            except Exception as sync_error:
                chroma_synced = False
                sync_warning = (
                    "Employee was removed from TiDB, but "
                    "the ChromaDB entry could not be removed."
                )

                print(
                    "Chroma sync warning on remove:",
                    type(sync_error).__name__,
                    str(sync_error),
                )

            return create_json_result(
                status="success",
                action="removed",
                database_synced=True,
                vector_index_synced=chroma_synced,
                warning=sync_warning,
                removed_record=removed_record,
            )

        return create_json_result(
            status="error",
            message="Unsupported employee tool.",
        )

    except (
        KeyError,
        TypeError,
        ValueError,
    ) as validation_error:
        db.rollback()

        return create_json_result(
            status="error",
            error_type="validation_error",
            message=str(validation_error),
        )

    except Exception as error:
        db.rollback()

        print(
            "Employee tool execution error:",
            type(error).__name__,
            str(error),
        )

        return create_json_result(
            status="error",
            error_type="database_error",
            message=(
                "The employee database operation failed."
            ),
        )