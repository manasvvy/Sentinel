import os
from openai import OpenAI

_client = None


def get_client():
    """Get or initialize OpenAI client."""
    global _client

    if _client is None:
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
    Call OpenAI LLM and return response text.

    Args:
        prompt: User input/question
        model: Model to use (default: gpt-3.5-turbo)

    Returns:
        Response text from the model

    Raises:
        ValueError: OPENAI_API_KEY environment variable is not set.
        openai.OpenAIError: Any API-level error (rate limit, invalid key, etc.).

    Note:
        Exceptions are intentionally NOT caught here. The caller (the FastAPI
        route) is responsible for returning a proper HTTP 500. Swallowing
        exceptions here caused /chat to return HTTP 200 with an error string
        embedded in the response body instead of a real error code.
    """
    client = get_client()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1000,
    )
    return response.choices[0].message.content
