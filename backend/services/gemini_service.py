
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Locate the .env file in the project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

API_KEY = os.getenv("GEMINI_API_KEY")


def ask_gemini(question, context):

    if not API_KEY:
        raise ValueError("Gemini API key not found in project root .env file")

    client = genai.Client(api_key=API_KEY)

    prompt = f"""
Answer the question using only the context below.

If the answer is not available in the context,
clearly say that the uploaded documents do not
contain the answer.

Context:
{context}

Question:
{question}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text
