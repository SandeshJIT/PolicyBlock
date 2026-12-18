"""LLM client: the only place that talks to the model provider (Gemini).

complete(prompt) -> str is the whole interface, so another provider can be
swapped in by changing just this file. The API key is read from backend/.env
(ignored by git) or the environment, never from code.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_OUTPUT_TOKENS = 4096


class LLMError(RuntimeError):
    """The model couldn't be called: no key, rate limit, or an API error."""


class RateLimitError(LLMError):
    """Gemini's free-tier limit was reached; trying again later will work."""


def complete(prompt: str) -> str:
    """Send one prompt and return the model's reply, asking for JSON."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise LLMError(
            "GEMINI_API_KEY is not set, so only the cached sample policies work. "
            "See the README to add a key for live extraction."
        )
    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0,
                max_output_tokens=MAX_OUTPUT_TOKENS,
            ),
        )
    except errors.APIError as error:
        if error.code == 429:
            raise RateLimitError(
                "Gemini's free-tier rate limit was reached. Wait a minute "
                "(or until tomorrow for the daily limit) and try again."
            ) from None
        raise LLMError(f"Gemini call failed ({error.code}): {error.message}") from None
    if not response.text:
        raise LLMError("Gemini returned an empty reply.")
    return response.text
