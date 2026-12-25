import os

from dotenv import load_dotenv
from google import genai


# Load environment variables
load_dotenv()


# Read Gemini API configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


# Validate API configuration
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing in the .env file")

if not GEMINI_MODEL:
    raise ValueError("GEMINI_MODEL is missing in the .env file")


# Initialize Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)


async def generate_response(user_message: str) -> str:
    """
    Send a user message to Gemini and return its response.
    """

    try:
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_message
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response")

        return response.text

    except Exception as e:
        raise RuntimeError(f"Gemini API Error: {str(e)}") from e