
import os
from dotenv import load_dotenv
from google import genai

# Load API key from the .env file
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")


def ask_gemini(question, context):

    if not API_KEY:
        raise ValueError("Gemini API key not found in .env")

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
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text
