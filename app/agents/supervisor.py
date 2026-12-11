from typing import Any, Dict

from sqlalchemy.orm import Session

from app.agents.employee_read_agent import (
    run_employee_read_agent,
)
from app.agents.employee_write_agent import (
    run_employee_write_agent,
)
from app.agents.employee_semantic_agent import (
    run_employee_semantic_agent,
)
from app.genai_client import (
    MODEL,
    ask_llm,
    client,
)


# =========================================================
# AGENT NAMES
# =========================================================

EMPLOYEE_READ_AGENT = "EMPLOYEE_READ_AGENT"
EMPLOYEE_WRITE_AGENT = "EMPLOYEE_WRITE_AGENT"
EMPLOYEE_SEMANTIC_AGENT = (
    "EMPLOYEE_SEMANTIC_AGENT"
)
GENERAL_AGENT = "GENERAL_AGENT"


# =========================================================
# SUPERVISOR INSTRUCTIONS
# =========================================================

SUPERVISOR_SYSTEM_PROMPT = """
You are a supervisor agent inside an Employee Management
System.

Your only responsibility is to select exactly one specialist
agent for the user's request.

AVAILABLE SPECIALISTS:

1. EMPLOYEE_READ_AGENT

Select EMPLOYEE_READ_AGENT when the user asks to retrieve,
search, filter, count, calculate, compare, or analyze current
employee database records.

Examples:

- List all employees.
- Get employee 4.
- Find employee Prajwal Sawant.
- How many employees are above age 30?
- Find employees with salary below 1000000.
- What is the average employee salary?
- Who has the highest salary?
- Show all QA Engineers.
- Count employees by designation.
- Compare employee salaries.

The Employee Read Agent is read-only and cannot change data.

2. EMPLOYEE_SEMANTIC_AGENT

Select EMPLOYEE_SEMANTIC_AGENT for meaning-based employee
searches involving roles, responsibilities, skills, job
similarity, or broad professional categories.

Examples:

- Find employees working in software development roles.
- Who has a role similar to application programming?
- Find employees associated with testing and quality.
- Which employees appear to have leadership roles?
- Find employees whose work is related to backend development.
- Who might be suitable for a software testing project?

This agent uses semantic similarity through Chroma and then
retrieves current employee values from TiDB.

Do not select this agent for exact counts, age comparisons,
salary filters, averages, minimums, maximums, or exact IDs.
Those requests belong to EMPLOYEE_READ_AGENT.

3. EMPLOYEE_WRITE_AGENT

Select EMPLOYEE_WRITE_AGENT when the user asks to create,
add, modify, update, replace, or remove employee database
records.

Examples:

- Create an employee.
- Add a new employee named Riya.
- Create multiple employees.
- Update employee 4.
- Change Rahul's salary.
- Change an employee's designation.
- Increase salaries of employees older than 30.
- Remove employee 4.
- Delete the employee named Rahul.
- Remove employees with salary below 1000000.

The Employee Write Agent is allowed to perform controlled
database-changing operations.


3. GENERAL_AGENT

Select GENERAL_AGENT when the request is a general knowledge,
programming, conceptual, or informational question that does
not require current employee records.

Examples:

- What is FastAPI?
- Explain SQLAlchemy.
- What is artificial intelligence?
- Explain REST APIs.
- What is tool calling?
- What is the difference between single-agent and multi-agent
  systems?


ROUTING RULES:

1. Reply with exactly one label.

2. Valid labels are:

EMPLOYEE_READ_AGENT
EMPLOYEE_WRITE_AGENT
EMPLOYEE_WRITE_AGENT
GENERAL_AGENT

3. Do not answer the user's question.

4. Do not explain the routing decision.

5. Do not use Markdown.

6. Do not call employee tools.

7. Read-only employee questions must go to
   EMPLOYEE_READ_AGENT.

8. Any request that changes database records must go to
   EMPLOYEE_WRITE_AGENT.

9. General questions must go to GENERAL_AGENT.

10. Words such as show, list, find, count, calculate, compare,
    average, highest, lowest, above, below, and filter normally
    indicate EMPLOYEE_READ_AGENT when the user is asking about
    existing employee records.

11. Words such as create, add, update, change, modify, replace,
    remove, and delete normally indicate EMPLOYEE_WRITE_AGENT
    when referring to employee records.

12. A request such as "show employees below salary 500000" is
    read-only. Do not confuse the word "below" with deletion.

13. A request such as "remove employees below salary 500000"
    changes data and must go to EMPLOYEE_WRITE_AGENT.
14. Meaning-based employee role, responsibility, skill, or
    job-similarity searches must go to EMPLOYEE_SEMANTIC_AGENT.

15. Exact employee counts, numeric comparisons, age conditions,
    salary conditions, averages, totals, minimums, maximums,
    names, and IDs must go to EMPLOYEE_READ_AGENT.

16. A request containing the word "role" is not automatically
    semantic. "Count employees whose designation is exactly
    QA Engineer" is exact and belongs to EMPLOYEE_READ_AGENT.

17. "Find employees with roles related to quality assurance"
    is meaning-based and belongs to EMPLOYEE_SEMANTIC_AGENT.

""".strip()


# =========================================================
# GENERAL AGENT INSTRUCTIONS
# =========================================================

GENERAL_AGENT_SYSTEM_PROMPT = """
You are a general technical assistant inside an Employee
Management System.

Answer general questions about:

- Python
- FastAPI
- SQLAlchemy
- TiDB
- ChromaDB
- REST APIs
- artificial intelligence
- LLMs
- RAG
- single-agent systems
- multi-agent systems
- software development

You do not have access to current employee database records.

Do not claim that you retrieved, created, updated, or removed
employee records.

Do not invent employee data.

Keep answers clear, concise, and technically accurate.
""".strip()


# =========================================================
# NORMALIZE SUPERVISOR OUTPUT
# =========================================================

def normalize_supervisor_decision(
    decision: str,
) -> str:
    """
    Remove harmless formatting added by the model.
    """

    normalized = (
        decision
        .strip()
        .upper()
        .replace("`", "")
        .replace("*", "")
        .replace(".", "")
        .replace('"', "")
        .replace("'", "")
    )

    return normalized.strip()


# =========================================================
# SELECT SPECIALIST
# =========================================================

def select_specialist_agent(
    prompt: str,
) -> str:
    """
    Ask the supervisor to select one specialist agent.

    The supervisor does not receive database tools.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError(
            "Prompt cannot be empty."
        )

    response = (
        client
        .chat
        .completions
        .create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        SUPERVISOR_SYSTEM_PROMPT
                    ),
                },
                {
                    "role": "user",
                    "content": cleaned_prompt,
                },
            ],
            temperature=0.0,
            max_tokens=20,
        )
    )

    decision = (
        response
        .choices[0]
        .message
        .content
    )

    if not decision:
        raise RuntimeError(
            "The supervisor returned "
            "an empty decision."
        )

    normalized_decision = (
        normalize_supervisor_decision(
            decision
        )
    )

    valid_agents = {
        EMPLOYEE_READ_AGENT,
        EMPLOYEE_SEMANTIC_AGENT,
        EMPLOYEE_WRITE_AGENT,
        GENERAL_AGENT,
    }

    if normalized_decision in valid_agents:
        return normalized_decision

    raise RuntimeError(
        "The supervisor returned an unsupported "
        f"decision: {decision}"
    )


# =========================================================
# GENERAL SPECIALIST
# =========================================================

def run_general_agent(
    prompt: str,
) -> Dict[str, Any]:
    """
    Run the general specialist without database access.
    """

    answer = ask_llm(
        prompt=prompt,
        temperature=0.2,
        max_tokens=800,
        system_instruction=(
            GENERAL_AGENT_SYSTEM_PROMPT
        ),
    )

    return {
        "answer": answer,
        "grounded": False,
        "retrieval_type": "general_agent",
        "selected_agent": GENERAL_AGENT,
        "database_changed": False,
        "executed_tools": [],
    }


# =========================================================
# MULTI-AGENT ORCHESTRATOR
# =========================================================

def run_multi_agent_system(
    prompt: str,
    db: Session,
) -> Dict[str, Any]:
    """
    Ask the supervisor to select one specialist and then
    delegate the original user request to that specialist.
    """

    selected_agent = (
        select_specialist_agent(
            prompt=prompt,
        )
    )

    print(
        "Supervisor selected:",
        selected_agent,
    )

    if selected_agent == EMPLOYEE_READ_AGENT:
        result = run_employee_read_agent(
            prompt=prompt,
            db=db,
        )

        return result
    if (
        selected_agent
        == EMPLOYEE_SEMANTIC_AGENT
    ):
        result = (
            run_employee_semantic_agent(
                prompt=prompt,
                db=db,
            )
        )

        return result
    if selected_agent == EMPLOYEE_WRITE_AGENT:
        result = run_employee_write_agent(
            prompt=prompt,
            db=db,
        )

        return result

    if selected_agent == GENERAL_AGENT:
        return run_general_agent(
            prompt=prompt,
        )

    raise RuntimeError(
        "No valid specialist agent "
        "was selected."
    )
