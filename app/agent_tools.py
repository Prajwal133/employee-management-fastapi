import json
from typing import Any, Dict
from sqlalchemy.orm import Session

from app.employee_index_service import (
    remove_employee_from_chroma,
    sync_employee_to_chroma,
)
from app.models import Employee

# =========================================================
# 1. JSON SCHEMAS EXPOSED TO AMAZON NOVA LITE
# =========================================================

EMPLOYEE_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "create_employee",
            "description": "Add a new employee record to the database and sync to ChromaDB.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Full name of the employee"},
                    "age": {"type": "integer", "description": "Age in years (18-100)"},
                    "designation": {"type": "string", "description": "Job title or role"},
                    "salary": {"type": "number", "description": "Annual salary in INR"},
                },
                "required": ["name", "age", "designation", "salary"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_employee",
            "description": "Fetch details of a specific employee by their numeric ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "integer", "description": "Numeric employee ID"},
                },
                "required": ["employee_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_employee",
            "description": "Update an existing employee's name, age, designation, or salary by ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "integer", "description": "Numeric ID of the employee to update"},
                    "name": {"type": "string", "description": "Updated name (optional)"},
                    "age": {"type": "integer", "description": "Updated age (optional)"},
                    "designation": {"type": "string", "description": "Updated job role (optional)"},
                    "salary": {"type": "number", "description": "Updated annual salary in INR (optional)"},
                },
                "required": ["employee_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_employee",
            "description": "Permanently delete an employee record from TiDB and ChromaDB using their ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "integer", "description": "Numeric ID of the employee to delete"},
                },
                "required": ["employee_id"],
            },
        },
    },
]

# =========================================================
# 2. PYTHON CRUD IMPLEMENTATIONS (TiDB + ChromaDB)
# =========================================================

def execute_employee_tool(
    tool_name: str,
    arguments: Dict[str, Any],
    db: Session,
) -> str:
    """
    Executes the requested CRUD tool against TiDB and keeps ChromaDB in sync.
    Returns a JSON string for the LLM to read.
    """
    try:
        if tool_name == "create_employee":
            new_emp = Employee(
                name=arguments["name"].strip(),
                age=int(arguments["age"]),
                designation=arguments["designation"].strip(),
                salary=float(arguments["salary"]),
            )
            db.add(new_emp)
            db.commit()
            db.refresh(new_emp)

            try:
                sync_employee_to_chroma(new_emp)
            except Exception as sync_err:
                print(f"Chroma sync warning on create: {sync_err}")

            return json.dumps({
                "status": "success",
                "action": "created",
                "employee": {
                    "id": new_emp.id,
                    "name": new_emp.name,
                    "age": new_emp.age,
                    "designation": new_emp.designation,
                    "salary": new_emp.salary,
                },
            })

        if tool_name == "get_employee":
            emp_id = int(arguments["employee_id"])
            emp = db.get(Employee, emp_id)
            if not emp:
                return json.dumps({"status": "not_found", "message": f"No employee exists with ID {emp_id}."})

            return json.dumps({
                "status": "success",
                "employee": {
                    "id": emp.id,
                    "name": emp.name,
                    "age": emp.age,
                    "designation": emp.designation,
                    "salary": emp.salary,
                },
            })

        if tool_name == "update_employee":
            emp_id = int(arguments["employee_id"])
            emp = db.get(Employee, emp_id)
            if not emp:
                return json.dumps({"status": "not_found", "message": f"No employee exists with ID {emp_id}."})

            if "name" in arguments and arguments["name"] is not None:
                emp.name = str(arguments["name"]).strip()
            if "age" in arguments and arguments["age"] is not None:
                emp.age = int(arguments["age"])
            if "designation" in arguments and arguments["designation"] is not None:
                emp.designation = str(arguments["designation"]).strip()
            if "salary" in arguments and arguments["salary"] is not None:
                emp.salary = float(arguments["salary"])

            db.commit()
            db.refresh(emp)

            try:
                sync_employee_to_chroma(emp)
            except Exception as sync_err:
                print(f"Chroma sync warning on update: {sync_err}")

            return json.dumps({
                "status": "success",
                "action": "updated",
                "employee": {
                    "id": emp.id,
                    "name": emp.name,
                    "age": emp.age,
                    "designation": emp.designation,
                    "salary": emp.salary,
                },
            })

        if tool_name == "delete_employee":
            emp_id = int(arguments["employee_id"])
            emp = db.get(Employee, emp_id)
            if not emp:
                return json.dumps({"status": "not_found", "message": f"No employee exists with ID {emp_id}."})

            deleted_info = {"id": emp.id, "name": emp.name, "designation": emp.designation}
            db.delete(emp)
            db.commit()

            try:
                remove_employee_from_chroma(emp_id)
            except Exception as sync_err:
                print(f"Chroma sync warning on delete: {sync_err}")

            return json.dumps({
                "status": "success",
                "action": "deleted",
                "deleted_employee": deleted_info,
            })

        return json.dumps({"status": "error", "message": f"Unknown tool: {tool_name}"})

    except Exception as error:
        db.rollback()
        return json.dumps({"status": "error", "message": str(error)})
