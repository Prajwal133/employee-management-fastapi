import json
import re
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.genai_client import (
    MODEL,
    client,
)
from app.tools.employee_tools import (
    EMPLOYEE_READ_TOOLS_SCHEMA,
    READ_ALLOWED_TOOLS,
    execute_employee_tool,
)


# =========================================================
# EMPLOYEE READ AGENT INSTRUCTIONS
# =========================================================

EMPLOYEE_READ_SYSTEM_PROMPT = """
You are a read-only Employee Database Agent.

Your responsibility is to answer questions using the current
employee records returned by the available read-only tools.

Employee fields are:

- id
- name
- age
- designation
- salary

You may handle requests such as:

- list all employees
- get an employee by ID
- find an employee by name
- count employees
- filter employees by age
- filter employees by salary
- filter employees by designation
- calculate minimum, maximum, total, or average salary
- compare employee values

For every employee-database question, first call the available
read-only tool to retrieve current employee records.

Use only the records returned by the tool.

Do not invent employee names, IDs, ages, designations, salaries,
counts, totals, averages, minimums, or maximums.

Apply numeric conditions exactly.

Examples:

- "age above 30" means age > 30
- "age at least 30" means age >= 30
- "salary below 1000000" means salary < 1000000
- "salary up to 1000000" means salary <= 1000000

When calculating an average:

1. Add the relevant values.
2. Divide by the correct matching-record count.
3. Do not include records that fail the condition.

If no records match, clearly say that no matching employees were
found.

You are strictly read-only.

Never create, update, or remove an employee record.
Never claim that you modified the database.
Never request a write tool.

Display actual employee names.

Use concise bullet points for multiple records.
Do not use Markdown tables.
""".strip()


# =========================================================
# EMPLOYEE READ AGENT
# =========================================================

def run_employee_read_agent(
    prompt: str,
    db: Session,
) -> Dict[str, Any]:
    """
    Run a read-only employee agent.

    The agent can only see and execute tools included in the
    read-only permission set.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError(
            "Prompt cannot be empty."
        )

    messages: List[Dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                EMPLOYEE_READ_SYSTEM_PROMPT
            ),
        },
        {
            "role": "user",
            "content": cleaned_prompt,
        },
    ]

    executed_any_tool = False
    executed_tool_names: List[str] = []
    for _step in range(3):
        response = (
            client
            .chat
            .completions
            .create(
                model=MODEL,
                messages=messages,
                tools=(
                    EMPLOYEE_READ_TOOLS_SCHEMA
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
                            "The read agent generated "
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
                                READ_ALLOWED_TOOLS
                            ),
                        )
                    )

                messages.append({
                    "role": "tool",
                    "tool_call_id": (
                        tool_call.id
                    ),
                    "content": tool_output,
                })

            continue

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
                "I could not produce an answer "
                "from the employee records."
            )

        return {
            "answer": final_answer,
            "grounded": executed_any_tool,
            "retrieval_type": (
                "employee_read_agent"
                if executed_any_tool
                else "employee_read_no_tool"
            ),
            "selected_agent": (
                "EMPLOYEE_READ_AGENT"
            ),
            "database_changed": False,
            "executed_tools": (
                executed_tool_names
            ),
        }

    return {
        "answer": (
            "The employee read agent reached "
            "its maximum number of tool-call steps."
        ),
        "grounded": executed_any_tool,
        "retrieval_type": (
            "employee_read_iteration_limit"
        ),
        "selected_agent": (
            "EMPLOYEE_READ_AGENT"
        ),
    }