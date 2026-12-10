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
            "name": "list_all_employees",
            "description": "Retrieve all current employee records from the HR database to find numeric IDs by name, age, role, or salary.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_employee_record",
            "description": "Add a new employee record to TiDB and sync to ChromaDB.",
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
            "name": "bulk_create_employee_records",
            "description": "Add multiple new employee records at once to TiDB and sync to ChromaDB.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employees": {
                        "type": "array",
                        "description": "List of employee objects to add",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "age": {"type": "integer"},
                                "designation": {"type": "string"},
                                "salary": {"type": "number"},
                            },
                            "required": ["name", "age", "designation", "salary"],
                        },
                    }
                },
                "required": ["employees"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_employee_record",
            "description": "Update an existing employee record's name, age, designation, or salary using their numeric ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "integer", "description": "Numeric database ID of the employee"},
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
            "name": "remove_employee_record",
            "description": "Remove an employee database record from the HR table using their numeric ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "integer", "description": "Numeric database ID of the record to remove"},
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
        if tool_name == "list_all_employees":
            employees = db.query(Employee).order_by(Employee.id).all()
            records = [
                {
                    "id": emp.id,
                    "name": emp.name,
                    "age": emp.age,
                    "designation": emp.designation,
                    "salary": emp.salary,
                }
                for emp in employees
            ]
            return json.dumps({
                "status": "success",
                "count": len(records),
                "records": records,
            })

        if tool_name == "create_employee_record":
            new_emp = Employee(
                name=str(arguments["name"]).strip(),
                age=int(arguments["age"]),
                designation=str(arguments["designation"]).strip(),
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
                "record": {
                    "id": new_emp.id,
                    "name": new_emp.name,
                    "age": new_emp.age,
                    "designation": new_emp.designation,
                    "salary": new_emp.salary,
                },
            })

        if tool_name == "bulk_create_employee_records":
            items = arguments.get("employees", [])
            if not items:
                return json.dumps({"status": "error", "message": "No employee records provided."})

            created = []
            for item in items:
                emp = Employee(
                    name=str(item["name"]).strip(),
                    age=int(item["age"]),
                    designation=str(item["designation"]).strip(),
                    salary=float(item["salary"]),
                )
                db.add(emp)
                created.append(emp)

            db.commit()

            result_list = []
            for emp in created:
                db.refresh(emp)
                try:
                    sync_employee_to_chroma(emp)
                except Exception as sync_err:
                    print(f"Chroma bulk sync warning for ID {emp.id}: {sync_err}")

                result_list.append({
                    "id": emp.id,
                    "name": emp.name,
                    "age": emp.age,
                    "designation": emp.designation,
                    "salary": emp.salary,
                })

            return json.dumps({
                "status": "success",
                "action": "bulk_created",
                "count": len(result_list),
                "records": result_list,
            })

        if tool_name == "update_employee_record":
            emp_id = int(arguments["employee_id"])
            emp = db.get(Employee, emp_id)
            if not emp:
                return json.dumps({"status": "not_found", "message": f"No employee exists with ID {emp_id}."})

            if arguments.get("name") is not None:
                emp.name = str(arguments["name"]).strip()
            if arguments.get("age") is not None:
                emp.age = int(arguments["age"])
            if arguments.get("designation") is not None:
                emp.designation = str(arguments["designation"]).strip()
            if arguments.get("salary") is not None:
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
                "record": {
                    "id": emp.id,
                    "name": emp.name,
                    "age": emp.age,
                    "designation": emp.designation,
                    "salary": emp.salary,
                },
            })

        if tool_name == "remove_employee_record":
            emp_id = int(arguments["employee_id"])
            emp = db.get(Employee, emp_id)
            if not emp:
                return json.dumps({"status": "not_found", "message": f"No employee exists with ID {emp_id}."})

            removed_info = {"id": emp.id, "name": emp.name, "designation": emp.designation}
            db.delete(emp)
            db.commit()

            try:
                remove_employee_from_chroma(emp_id)
            except Exception as sync_err:
                print(f"Chroma sync warning on remove: {sync_err}")

            return json.dumps({
                "status": "success",
                "action": "removed",
                "removed_record": removed_info,
            })

        return json.dumps({"status": "error", "message": f"Unknown tool: {tool_name}"})

    except Exception as error:
        db.rollback()
        return json.dumps({"status": "error", "message": str(error)})
