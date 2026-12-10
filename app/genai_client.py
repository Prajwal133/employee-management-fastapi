import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# ---------------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# ---------------------------------------------------------

# app/genai_client.py
# parent        = app
# parent.parent = employee_management
BASE_DIR = Path(__file__).resolve().parent.parent

ENV_FILE = BASE_DIR / ".env"


# Load .env for local development.
# In Render, environment variables are supplied by Render.
load_dotenv(
    dotenv_path=ENV_FILE,
    override=False
)


# ---------------------------------------------------------
# READ GENERATIVE ENGINE CONFIGURATION
# ---------------------------------------------------------

API_KEY = os.getenv("GENAI_API_KEY")

BASE_URL = os.getenv(
    "GENAI_BASE_URL",
    "https://openai.generative.engine.capgemini.com/v1"
)

MODEL = os.getenv(
    "GENAI_MODEL",
    "amazon.nova-lite-v1:0"
)


# ---------------------------------------------------------
# VALIDATE CONFIGURATION
# ---------------------------------------------------------

def validate_configuration() -> None:
    """
    Checks whether the required Generative Engine configuration
    is available.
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


# ---------------------------------------------------------
# CREATE THE OPENAI-COMPATIBLE CLIENT
# ---------------------------------------------------------

validate_configuration()


client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    timeout=60.0
)


# ---------------------------------------------------------
# DEFAULT SYSTEM INSTRUCTION
# ---------------------------------------------------------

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
"""


# ---------------------------------------------------------
# REUSABLE LLM FUNCTION
# ---------------------------------------------------------

def ask_llm(
    prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 800,
    system_instruction: str = DEFAULT_SYSTEM_INSTRUCTION
) -> str:
    """
    Sends a user-provided prompt to the Capgemini Generative
    Engine and returns the text response.

    The user's prompt is accepted as a function argument.
    It is not hardcoded.
    """

    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        raise ValueError("Prompt cannot be empty")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_instruction
            },
            {
                "role": "user",
                "content": cleaned_prompt
            }
        ],
        temperature=temperature,
        max_tokens=max_tokens
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "The Generative Engine returned an empty response"
        )

    return answer.strip()


# ---------------------------------------------------------
# DIRECT CONNECTION TEST
# ---------------------------------------------------------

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
                f"\nConnection test failed: "
                f"{type(error).__name__}: {error}"
            )