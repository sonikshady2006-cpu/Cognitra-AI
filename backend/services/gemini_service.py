
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash"
)

client = None

if API_KEY:
    client = genai.Client(api_key=API_KEY)


# --------------------------------------------------
# SYSTEM INSTRUCTIONS
# --------------------------------------------------

SYSTEM_INSTRUCTION = """
You are Cognitra AI, an AI-powered digital memory assistant.

Your responsibilities:

1. Answer questions clearly and accurately.
2. Give priority to information from uploaded PDF documents.
3. Use the provided document context whenever it contains relevant information.
4. Do not invent facts or pretend information exists in the documents.
5. If the document context does not contain the answer, clearly say so.
6. You may then provide a separate general-knowledge explanation.
7. Clearly distinguish document-based information from general knowledge.
8. Use simple and understandable English.
9. Maintain the conversation context when previous messages are provided.
10. If the question is unrelated to the uploaded documents,
    answer it using general knowledge.

Always be helpful, accurate and honest.
"""


# --------------------------------------------------
# FORMAT CONVERSATION HISTORY
# --------------------------------------------------

def format_history(history):
    """Convert previous messages into readable text."""

    if not history:
        return "No previous conversation."

    formatted_history = []

    for message in history:

        if isinstance(message, dict):
            role = message.get("role", "user")
            content = message.get("content", "")

        else:
            continue

        if content:
            formatted_history.append(
                f"{role.upper()}: {content}"
            )

    return "\n".join(formatted_history)


# --------------------------------------------------
# CREATE PROMPT
# --------------------------------------------------

def create_prompt(question, context="", history=None):
    """Prepare the complete prompt for Gemini."""

    conversation_history = format_history(history)

    if context and context.strip():

        document_section = f"""
UPLOADED DOCUMENT CONTEXT:

{context}

Use this context as the primary source for answering.
"""

    else:

        document_section = """
UPLOADED DOCUMENT CONTEXT:

No relevant information was found in the uploaded documents.

Answer using general knowledge and clearly mention
that the answer was not found in the uploaded documents.
"""

    prompt = f"""
{SYSTEM_INSTRUCTION}

PREVIOUS CONVERSATION:
{conversation_history}

{document_section}

USER QUESTION:
{question}

INSTRUCTIONS:
- Answer the user's question directly.
- Prioritize the uploaded document context.
- Never claim that something is written in a PDF unless
  the supplied context supports that claim.
- If the context is incomplete, explain what is missing.
- Separate general knowledge from document-based information.
- Do not repeat the entire document unnecessarily.

YOUR ANSWER:
"""

    return prompt


# --------------------------------------------------
# ASK GEMINI
# --------------------------------------------------

def ask_gemini(question, context="", history=None):
    """
    Send a question and document context to Gemini.

    Returns a text answer.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not API_KEY or client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. "
            "Please add it to your project's .env file."
        )

    prompt = create_prompt(
        question=question,
        context=context,
        history=history
    )

    max_attempts = 3

    for attempt in range(max_attempts):

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            answer = response.text

            if not answer:
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return answer.strip()

        except Exception as error:

            print(
                f"Gemini API attempt {attempt + 1} failed: {error}"
            )

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    f"Gemini API request failed: {str(error)}"
                )

            time.sleep(2 ** attempt)

    raise RuntimeError("Unable to generate an answer.")


# --------------------------------------------------
# TEST GEMINI CONNECTION
# --------------------------------------------------

def test_gemini_connection():
    """Check whether Gemini API is responding."""

    if not API_KEY or client is None:
        return False

    try:

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents="Reply with: Cognitra AI connection successful."
        )

        return bool(response.text)

    except Exception as error:

        print(f"Gemini connection test failed: {error}")
        return False
