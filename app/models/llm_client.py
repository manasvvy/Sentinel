import os
from typing import Optional

# Lazy-initialize the OpenAI client once per process lifetime.
# Bug history: the ImportError used to be silently swallowed and re-raised
# with an opaque message, hiding whether the real issue was a missing package,
# an unset API key, or the wrong Python interpreter being used.
_client = None


def get_client():
    """
    Get or initialize the OpenAI client.

    Raises:
        ImportError: If the openai package is not installed in the active
            Python environment. Run: pip install -r requirements.txt
        ValueError: If OPENAI_API_KEY is not set in the environment.
    """
    global _client
    if _client is None:
        # Let ImportError propagate naturally — the original message already
        # tells the user what to do ("No module named 'openai'").
        from openai import OpenAI  # noqa: PLC0415

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is not set. "
                "Add it to your .env file (local dev) or Render environment variables (production)."
            )
        _client = OpenAI(api_key=api_key)
    return _client


def call_llm(prompt: str, model: str = "gpt-3.5-turbo") -> str:
    """
    Call the OpenAI chat completion API and return the response text.

    Args:
        prompt: The user's input message.
        model:  OpenAI model identifier (default: gpt-3.5-turbo).

    Returns:
        The model's response text.

    Raises:
        ImportError: openai package not available in this Python environment.
        ValueError: OPENAI_API_KEY environment variable is not set.
        openai.OpenAIError: Any API-level error (rate limit, invalid key, etc.).

    Note:
        Exceptions are intentionally NOT caught here. The caller (the FastAPI
        route) is responsible for catching and returning an appropriate HTTP
        error. Swallowing exceptions here would cause /chat to return HTTP 200
        with an error string instead of a proper HTTP 500 response.
    """
    client = get_client()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1000,
    )
    return response.choices[0].message.content
