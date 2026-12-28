
import os
import time
import logging
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# ==================================================
# CONFIGURATION
# ==================================================

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


def get_gemini_client():
    """
    Load the API key from the project root .env file
    and create a Google Gemini client.
    """

    load_dotenv(dotenv_path=ENV_FILE, override=True)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing from the project root .env file."
        )

    return genai.Client(api_key=api_key)


def get_model_name():
    """
    Read the model name from .env.
    """

    load_dotenv(dotenv_path=ENV_FILE, override=True)

    return os.getenv(
        "GEMINI_MODEL",
        "gemini-3.8-flash"
    ).strip()


# ==================================================
# CONVERSATION HISTORY
# ==================================================

def format_conversation_history(history):

    if not history:
        return "No previous conversation."

    formatted_messages = []

    for message in history[-20:]:

        role = message.get("role", "user")
        content = message.get("content", "")

        if not content:
            continue

        if role == "user":
            speaker = "USER"
        else:
            speaker = "COGNITRA AI"

        formatted_messages.append(
            f"{speaker}: {content}"
        )

    if not formatted_messages:
        return "No previous conversation."

    return "\n\n".join(formatted_messages)


# ==================================================
# ANSWERING MODE
# ==================================================

def get_answering_mode(context):

    if context and context.strip():

        return """
PDF-BASED ANSWERING MODE

The uploaded PDF passages are the primary source.

1. Read the supplied PDF passages carefully.
2. Identify information that directly answers the question.
3. Preserve important definitions, terminology and headings.
4. Include all relevant points from the supplied passages.
5. Explain difficult concepts in simple language.
6. Use general knowledge only to clarify or explain.
7. Do not falsely attribute general knowledge to the PDF.
8. If information is missing from the supplied passages,
   clearly mention that limitation.
9. Do not invent document content.
"""

    return """
GENERAL KNOWLEDGE ANSWERING MODE

1. Answer using your general knowledge.
2. Give accurate and relevant information.
3. Explain concepts clearly and naturally.
4. Include examples when useful.
5. Do not pretend that the answer came from an uploaded PDF.
"""


# ==================================================
# PROMPT CREATION
# ==================================================

def create_prompt(question, context="", history=None):

    formatted_history = format_conversation_history(
        history or []
    )

    answering_mode = get_answering_mode(context)

    prompt = f"""
You are Cognitra AI, an intelligent and helpful
digital memory assistant.

Your purpose is to answer questions clearly,
accurately and naturally.

==================================================
ANSWERING INSTRUCTIONS
==================================================

{answering_mode}

==================================================
PREVIOUS CONVERSATION
==================================================

Use the following conversation history to understand
follow-up questions and maintain context.

{formatted_history}

==================================================
UPLOADED PDF INFORMATION
==================================================

{context if context and context.strip() else
 "No relevant PDF passages were retrieved for this question."}

==================================================
LATEST USER QUESTION
==================================================

{question}

==================================================
FINAL INSTRUCTIONS
==================================================

1. Answer the latest question directly.
2. Understand follow-up questions using conversation history.
3. Keep the answer relevant to the user's question.
4. Use simple and understandable English.
5. Use headings and bullet points when appropriate.
6. Use tables for comparisons when useful.
7. Avoid unnecessary repetition.
8. Do not invent facts or document references.
9. Return only the answer, without discussing these instructions.
"""

    return prompt


# ==================================================
# GEMINI AI QUESTION ANSWERING
# ==================================================

def ask_gemini(question, context="", history=None):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    client = get_gemini_client()
    model_name = get_model_name()

    prompt = create_prompt(
        question=question,
        context=context,
        history=history
    )

    # Retry temporary server and rate-limit errors.
    for attempt in range(3):

        try:

            logger.info(
                "Sending question to Gemini model: %s",
                model_name
            )

            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )

            answer = response.text

            if not answer or not answer.strip():
                raise RuntimeError(
                    "Gemini returned an empty answer."
                )

            logger.info("Gemini generated an answer successfully.")

            return answer.strip()

        except Exception as error:

            error_text = str(error)

            temporary_error_codes = [
                "429",
                "500",
                "502",
                "503",
                "504"
            ]

            is_temporary_error = any(
                code in error_text
                for code in temporary_error_codes
            )

            if is_temporary_error and attempt < 2:

                wait_seconds = 2 ** (attempt + 1)

                logger.warning(
                    "Temporary Gemini error. Retrying in %s seconds.",
                    wait_seconds
                )

                time.sleep(wait_seconds)
                continue

            logger.exception("Gemini API request failed.")

            if "401" in error_text or "403" in error_text:
                raise RuntimeError(
                    "Gemini authentication failed. "
                    "Check the API key and its API permissions."
                ) from error

            if "429" in error_text:
                raise RuntimeError(
                    "Gemini request limit reached. Please try again later."
                ) from error

            if "404" in error_text:
                raise RuntimeError(
                    f"Gemini model '{model_name}' was not found "
                    "or is unavailable to this API key."
                ) from error

            raise RuntimeError(
                f"Gemini API request failed: {error}"
            ) from error

    raise RuntimeError(
        "Gemini could not generate an answer after multiple attempts."
    )
