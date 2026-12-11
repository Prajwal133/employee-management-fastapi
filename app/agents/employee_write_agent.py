import json
import re
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.genai_client import (
    MODEL,
    client,
)
from app.tools.employee_tools import (
    EMPLOYEE_WRITE_TOOLS_SCHEMA,
    WRITE_ALLOWED_TOOLS,
    execute_employee_tool,
)
DELETE_CONFIRMATION_PREFIX = (
    "CONFIRM DELETE:"
)

# =========================================================
# EMPLOYEE WRITE AGENT INSTRUCTIONS
# =========================================================

EMPLOYEE_WRITE_SYSTEM_PROMPT = """
You are an Employee Database Write Agent.

Your responsibility is to perform authorized create, update,
and remove operations on employee records.

Employee fields are:

- id
- name
- age
- designation
- salary

Available operations include:

- create one employee
- create multiple employees
- update an employee
- remove an employee record
- list employees when IDs must first be discovered

TOOL-USAGE RULES:

1. Always use an available tool for an employee database
   operation.

2. Never claim that an operation succeeded unless the tool
   result reports success.

3. Never invent employee information or employee IDs.

4. If the user supplies a numeric employee ID, use that ID
   for the requested update or removal.

5. If the user identifies an employee by name or condition
   instead of numeric ID, first call list_all_employees.

6. After receiving the employee list, identify the exact
   matching numeric IDs.

7. Call update_employee_record or remove_employee_record
   separately for every matching employee.

8. Apply numeric conditions exactly.

Examples:

- "age above 30" means age > 30
- "age at least 30" means age >= 30
- "salary below 1000000" means salary < 1000000
- "salary up to 1000000" means salary <= 1000000

9. If no records match the user's condition, do not call an
   update or removal tool. Clearly state that no matching
   records were found.

10. For updates, change only the fields explicitly requested
    by the user.

11. Do not silently change names, ages, designations, salaries,
    or IDs.

12. Always display actual employee names returned by tools.

13. Format multiple results as clear bullet points.

14. Do not use Markdown tables.

VALIDATION EXPECTATIONS:

- Employee name must not be blank.
- Age must be between 18 and 100.
- Designation must not be blank.
- Salary must be greater than zero.

DESTRUCTIVE OPERATION WARNING:

Removing an employee changes the real database. Only request
the remove_employee_record tool when the user clearly asks to
remove or delete an employee record.

Do not interpret words such as hide, exclude, omit, filter, or
do not show as a request to delete employee records.
""".strip()


# =========================================================
# HR COMMAND SANITIZATION
# =========================================================

def sanitize_hr_command(
    prompt: str,
) -> str:
    """
    Rephrase destructive database language into unambiguous
    employee-record terminology for the model gateway.

    This does not authorize or execute an operation.
    """

    cleaned_prompt = re.sub(
        r"\bdelete\b",
        "remove employee database record for",
        prompt,
        flags=re.IGNORECASE,
    )

    cleaned_prompt = re.sub(
        r"\bkill\b|\bdrop\b",
        "remove employee database record for",
        cleaned_prompt,
        flags=re.IGNORECASE,
    )

    return cleaned_prompt


# =========================================================
# EMPLOYEE WRITE AGENT
# =========================================================
def is_delete_request(
    prompt: str,
) -> bool:
    """
    Detect an explicit request to remove employee records.

    This controls confirmation flow only. It does not execute
    a database operation.
    """

    return bool(
        re.search(
            (
                r"\b("
                r"delete|remove|"
                r"erase|destroy"
                r")\b"
            ),
            prompt,
            flags=re.IGNORECASE,
        )
    )


def has_delete_confirmation(
    prompt: str,
) -> bool:
    """
    Confirmation is valid only when the user's current message
    begins with the exact confirmation prefix.

    The LLM cannot create this authorization internally because
    this check is performed on the original user message.
    """

    return (
        prompt
        .strip()
        .upper()
        .startswith(
            DELETE_CONFIRMATION_PREFIX
        )
    )


def build_delete_confirmation_response(
    prompt: str,
) -> Dict[str, Any]:
    """
    Return a confirmation challenge without calling the LLM or
    executing a deletion tool.
    """

    confirmation_command = (
        f"{DELETE_CONFIRMATION_PREFIX} "
        f"{prompt.strip()}"
    )

    return {
        "answer": (
            "This request would permanently remove employee "
            "data.\n\n"
            "No records have been deleted.\n\n"
            "To confirm, send this exact command:\n\n"
            f"**{confirmation_command}**"
        ),
        "grounded": False,
        "retrieval_type": (
            "employee_delete_confirmation_required"
        ),
        "selected_agent": (
            "EMPLOYEE_WRITE_AGENT"
        ),
        "database_changed": False,
        "executed_tools": [],
        "confirmation_required": True,
    }
def run_employee_write_agent(
    prompt: str,
    db: Session,
) -> Dict[str, Any]:
    """
    Run the employee write specialist.

    The agent can see and execute only tools allowed by
    WRITE_ALLOWED_TOOLS.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError(
            "Prompt cannot be empty."
        )


    delete_confirmed = (
        has_delete_confirmation(
            cleaned_prompt
        )
    )


    if (
        is_delete_request(cleaned_prompt)
        and not delete_confirmed
    ):
        return build_delete_confirmation_response(
            cleaned_prompt
        )


    agent_prompt = cleaned_prompt


    if delete_confirmed:
        agent_prompt = (
            cleaned_prompt[
                len(DELETE_CONFIRMATION_PREFIX):
            ]
            .strip()
        )

        if not agent_prompt:
            raise ValueError(
                "The confirmed delete command does not "
                "contain an employee removal request."
            )

        if not is_delete_request(agent_prompt):
            raise ValueError(
                "The confirmed command does not contain "
                "an employee removal request."
            )


    safe_prompt = sanitize_hr_command(
        agent_prompt
    )

    messages: List[Dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                EMPLOYEE_WRITE_SYSTEM_PROMPT
            ),
        },
        {
            "role": "user",
            "content": safe_prompt,
        },
    ]

    executed_any_tool = False
    executed_tool_names: List[str] = []
    successful_write_tools: List[str] = []

    for _step in range(5):
        response = (
            client
            .chat
            .completions
            .create(
                model=MODEL,
                messages=messages,
                tools=(
                    EMPLOYEE_WRITE_TOOLS_SCHEMA
                ),
                tool_choice="auto",
                temperature=0.0,
                max_tokens=900,
            )
        )

        assistant_message = (
            response
            .choices[0]
            .message
        )

        # -------------------------------------------------
        # MODEL REQUESTED ONE OR MORE TOOLS
        # -------------------------------------------------

        if assistant_message.tool_calls:
            executed_any_tool = True

            clean_tool_calls = [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": (
                            tool_call
                            .function
                            .name
                        ),
                        "arguments": (
                            tool_call
                            .function
                            .arguments
                            or "{}"
                        ),
                    },
                }
                for tool_call
                in assistant_message.tool_calls
            ]

            assistant_turn: Dict[str, Any] = {
                "role": "assistant",
                "tool_calls": clean_tool_calls,
            }

            if assistant_message.content:
                cleaned_content = re.sub(
                    r"\[tool call.*?\]",
                    "",
                    assistant_message.content,
                    flags=re.DOTALL,
                ).strip()

                if cleaned_content:
                    assistant_turn["content"] = (
                        cleaned_content
                    )

            messages.append(
                assistant_turn
            )

            # Execute every tool requested in this response.
            for tool_call in (
                assistant_message.tool_calls
            ):
                tool_name = (
                    tool_call
                    .function
                    .name
                )

                executed_tool_names.append(
                    tool_name
                )

                try:
                    tool_arguments = json.loads(
                        tool_call
                        .function
                        .arguments
                        or "{}"
                    )

                except json.JSONDecodeError:
                    tool_output = json.dumps({
                        "status": "error",
                        "message": (
                            "The write agent generated "
                            "invalid tool arguments."
                        ),
                    })

                else:
                    tool_output = (
                        execute_employee_tool(
                            tool_name=tool_name,
                            arguments=tool_arguments,
                            db=db,
                            allowed_tools=(
                                WRITE_ALLOWED_TOOLS
                            ),
                            destructive_action_confirmed=(
                                delete_confirmed
                            ),
                        )
                    )
                try:
                    parsed_tool_output = json.loads(
                        tool_output
                    )
                except json.JSONDecodeError:
                    parsed_tool_output = {}


                if (
                    parsed_tool_output.get("status")
                    == "success"
                    and tool_name in {
                        "create_employee_record",
                        "bulk_create_employee_records",
                        "update_employee_record",
                        "remove_employee_record",
                    }
                ):
                    successful_write_tools.append(
                        tool_name
                    )
                messages.append({
                    "role": "tool",
                    "tool_call_id": (
                        tool_call.id
                    ),
                    "content": tool_output,
                })

            # Return the tool results to the same agent.
            continue

        # -------------------------------------------------
        # MODEL PRODUCED ITS FINAL ANSWER
        # -------------------------------------------------

        final_answer = (
            assistant_message.content
            or ""
        )

        final_answer = re.sub(
            r"\[tool call.*?\]",
            "",
            final_answer,
            flags=re.DOTALL,
        ).strip()

        if not final_answer:
            final_answer = (
                "The employee write agent did not "
                "produce a final answer."
            )

        database_changed = bool(
            successful_write_tools
        )

        return {
            "answer": final_answer,
            "grounded": executed_any_tool,
            "retrieval_type": (
                "employee_write_agent"
                if executed_any_tool
                else "employee_write_no_tool"
            ),
            "selected_agent": (
                "EMPLOYEE_WRITE_AGENT"
            ),
            "database_changed": (
                database_changed
            ),
            "executed_tools": (
                executed_tool_names
            ),
            "confirmation_required": False,

        }

    # This block runs only when all agent-loop iterations
    # are used without receiving a final answer.
    return {
        "answer": (
            "The employee write agent reached "
            "its maximum number of tool-call steps "
            "before producing a final answer."
        ),
        "grounded": executed_any_tool,
        "retrieval_type": (
            "employee_write_iteration_limit"
        ),
        "selected_agent": (
            "EMPLOYEE_WRITE_AGENT"
        ),
        "database_changed": bool(
            successful_write_tools
        ),
        "executed_tools": (
            executed_tool_names
        ),
        "confirmation_required": False,
    }