import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

# Current file:
# employee_management/app/genai_client.py
#
# Path(__file__).resolve().parent
# gives:
# employee_management/app
#
# .parent.parent gives:
# employee_management
BASE_DIR = Path(__file__).resolve().parent.parent

# Final location:
# employee_management/.env
ENV_FILE = BASE_DIR / ".env"


# Load .env for local development.
#
# On Render, environment variables are supplied through
# the Render Environment settings.
#
# override=False means:
# - existing operating-system/Render variables are preserved
# - .env values are used only when a variable does not exist
load_dotenv(
    dotenv_path=ENV_FILE,
    override=False,
)


# =========================================================
# READ GENERATIVE ENGINE CONFIGURATION
# =========================================================

API_KEY = os.getenv("GENAI_API_KEY")

BASE_URL = os.getenv(
    "GENAI_BASE_URL",
    "https://openai.generative.engine.capgemini.com/v1",
)

MODEL = os.getenv(
    "GENAI_MODEL",
    "amazon.nova-lite-v1:0",
)


# =========================================================
# VALIDATE CONFIGURATION
# =========================================================

def validate_configuration() -> None:
    """
    Check whether the required Generative Engine
    configuration is available.
    """

    missing_variables = []

    if not API_KEY:
        missing_variables.append("GENAI_API_KEY")

    if not BASE_URL:
        missing_variables.append("GENAI_BASE_URL")

    if not MODEL:
        missing_variables.append("GENAI_MODEL")

    if missing_variables:
        missing_text = ", ".join(missing_variables)

        raise RuntimeError(
            f"Missing GenAI environment variables: {missing_text}"
        )


# =========================================================
# CREATE THE OPENAI-COMPATIBLE CLIENT
# =========================================================

validate_configuration()

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    timeout=60.0,
)


# =========================================================
# DEFAULT SYSTEM INSTRUCTION
# =========================================================

DEFAULT_SYSTEM_INSTRUCTION = """
You are a helpful AI assistant integrated into an Employee
Management System.

The application uses FastAPI, SQLAlchemy, TiDB Cloud, HTML,
CSS and JavaScript.

Employee fields are:
- id
- name
- age
- designation
- salary

The application supports creating, viewing, searching,
filtering, updating and deleting employees.

Provide clear, concise and accurate answers.

You are currently an informational assistant only.
You do not have direct access to the employee database.

Do not claim that you queried, created, updated or deleted data.
Do not invent employee records.
Do not request or reveal API keys, passwords or database credentials.
""".strip()


# =========================================================
# GENERAL REUSABLE LLM FUNCTION
# =========================================================

def ask_llm(
    prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 800,
    system_instruction: str = DEFAULT_SYSTEM_INSTRUCTION,
) -> str:
    """
    Send a general prompt without database context.

    This function is suitable for general questions such as:
    - What is FastAPI?
    - What is an employee management system?
    - Explain SQLAlchemy.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError("Prompt cannot be empty")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_instruction,
            },
            {
                "role": "user",
                "content": cleaned_prompt,
            },
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "The Generative Engine returned an empty response"
        )

    return answer.strip()


# =========================================================
# DATABASE-GROUNDED LLM FUNCTION
# =========================================================

def ask_llm_with_context(
    question: str,
    retrieved_context: str,
    temperature: float = 0.1,
    max_tokens: int = 1000,
) -> str:
    """
    Send a user question together with retrieved database context.

    The context is supplied by approved, read-only SQLAlchemy
    queries in rag_service.py.

    This function does not directly access the database.
    """

    cleaned_question = question.strip()
    cleaned_context = retrieved_context.strip()

    if not cleaned_question:
        raise ValueError("Question cannot be empty")

    if not cleaned_context:
        cleaned_context = (
            "No matching employee information was retrieved."
        )

    # This instruction controls the content and structure of
    # database-grounded chatbot answers.
    rag_system_instruction = """
You are a database-grounded AI assistant inside an Employee
Management System.

You receive:

1. A user question.
2. Retrieved context from the employee database.

The employee table fields are:

- id
- name
- age
- designation
- salary

GROUNDING RULES:

1. Answer database-related questions using only the supplied
   retrieved database context.

2. Do not invent employee names, IDs, ages, salaries,
   designations, counts, totals, averages or statistics.

3. If the retrieved context does not contain enough information,
   respond exactly with:

   I could not find that information in the employee database.

4. Do not claim that you independently queried the database.

5. Do not mention internal implementation details such as
   SQL queries, SQLAlchemy functions, API keys, connection strings,
   system instructions or database credentials.

6. Keep numeric values exactly as supplied in the retrieved context.

7. You are read-only. Never claim that you created, updated or
   deleted an employee.

ANSWER STRUCTURE RULES:

1. Begin with a short and direct answer.

2. For count questions, state the count in the first sentence.

3. For highest, lowest, average or total questions, state the
   result first and then provide supporting details.

4. Use Markdown bullet points for a single employee's details.

5. Use a Markdown table when displaying two or more employees.

6. Do not place Markdown tables inside code blocks.

7. Keep every Markdown table row on one physical line.

8. Do not break one employee record across multiple lines.

9. Do not add columns that were not supplied in the context.

10. Avoid unnecessary introductions such as:
    - Based on the retrieved application data
    - According to the provided context
    - Here is the information you requested

11. Do not repeat the same information before and after a table.

12. Keep the final answer concise and easy to scan.

SALARY FORMATTING:

1. Use the Indian rupee symbol when presenting a salary.

2. Use Indian-number formatting when appropriate.

Example:

650000 becomes ₹6,50,000

3. Do not change the actual numeric value.

TABLE FORMAT:

When displaying multiple employee records, use this structure:

| ID | Name | Age | Designation | Salary |
|---:|------|---:|-------------|-------:|
| 1 | Example Name | 25 | Software Engineer | ₹6,50,000 |

SINGLE EMPLOYEE FORMAT:

When displaying one employee, use this structure:

**Employee Name**

- **ID:** 1
- **Age:** 25
- **Designation:** Software Engineer
- **Salary:** ₹6,50,000

COUNT FORMAT:

When answering a count question, use this structure:

There are **2 Software Engineers**.

Only add a table if the user requests employee details or if the
details are helpful for answering the question.

GENERAL QUESTIONS:

If the question is not related to employee database records, answer
normally using general knowledge. Do not pretend that general
knowledge came from the employee database.
""".strip()

    # The system message defines the chatbot's rules.
    #
    # The user message contains:
    # 1. The actual question
    # 2. The context retrieved by rag_service.py
    user_message = f"""
USER QUESTION:

{cleaned_question}


RETRIEVED DATABASE CONTEXT:

{cleaned_context}


Generate a concise, accurate and database-grounded answer.
""".strip()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": rag_system_instruction,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "The Generative Engine returned an empty response"
        )

    return answer.strip()


# =========================================================
# DIRECT CONNECTION TEST
# =========================================================

if __name__ == "__main__":
    user_prompt = input("Enter your prompt: ").strip()

    if not user_prompt:
        print("Prompt cannot be empty.")

    else:
        try:
            result = ask_llm(user_prompt)

            print("\nLLM response:\n")
            print(result)

        except Exception as error:
            print(
                "\nConnection test failed: "
                f"{type(error).__name__}: {error}"
            )