import json
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.agent_tools import EMPLOYEE_TOOLS_SCHEMA, execute_employee_tool
from app.genai_client import MODEL, client

AGENT_SYSTEM_PROMPT = (
    "You are an Agentic HR Assistant connected to the Employee Management database. "
    "Use the provided tools to create, read, update, or delete employee records when requested. "
    "Always display actual employee names (never write 'Employee Name'). "
    "Never use Markdown tables (no '|' pipe characters); format details cleanly using bullet points."
)

def run_employee_agent(prompt: str, db: Session) -> Dict[str, Any]:
    """
    Executes the multi-step tool-calling loop with Amazon Nova Lite.
    """
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    # Step 1: Ask Nova Lite with CRUD tools enabled
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=EMPLOYEE_TOOLS_SCHEMA,
        tool_choice="auto",
        temperature=0.1,
        max_tokens=800,
    )

    assistant_message = response.choices[0].message

    # Step 2: If Nova Lite chose to call one or more CRUD tools, execute them
    if assistant_message.tool_calls:
        messages.append(assistant_message.model_dump(exclude_none=True))

        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments or "{}")

            tool_output = execute_employee_tool(
                tool_name=tool_name,
                arguments=tool_args,
                db=db,
            )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_output,
            })

        # Step 3: Send tool execution results back to Nova Lite for final user response
        final_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.1,
            max_tokens=800,
        )

        return {
            "answer": final_response.choices[0].message.content,
            "grounded": True,
            "retrieval_type": "agentic_crud_tool",
        }

    # Fallback if no tool was invoked
    return {
        "answer": assistant_message.content or "Action completed.",
        "grounded": True,
        "retrieval_type": "agentic_crud_tool",
    }
