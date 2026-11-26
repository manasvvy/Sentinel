"""
Tests for app/models/llm_client.py

Covers:
- Missing OPENAI_API_KEY raises ValueError with a clear message (not a silent string return)
- missing openai package raises ImportError (simulated via sys.modules patching)
- Successful call returns the model response text
- OpenAI API errors propagate as exceptions (not silent string returns)
- Model override is forwarded to the API
- get_client() singleton is reset properly between tests
"""

import importlib
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch, PropertyMock


def _reset_client():
    """Reset the module-level _client singleton between tests."""
    import app.models.llm_client as mod
    mod._client = None


class TestGetClientMissingApiKey(unittest.TestCase):
    def setUp(self):
        _reset_client()

    def tearDown(self):
        _reset_client()

    def test_missing_api_key_raises_value_error(self):
        """get_client() must raise ValueError with a clear message when OPENAI_API_KEY is unset."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("OPENAI_API_KEY", None)
            from app.models.llm_client import get_client
            with self.assertRaises(ValueError) as ctx:
                get_client()
        msg = str(ctx.exception)
        self.assertIn("OPENAI_API_KEY", msg, "Error should mention the env var name")

    def test_missing_api_key_message_is_actionable(self):
        """The ValueError message should tell the user what to do."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("OPENAI_API_KEY", None)
            from app.models.llm_client import get_client
            with self.assertRaises(ValueError) as ctx:
                get_client()
        msg = str(ctx.exception).lower()
        # Must mention both env var and at least one fix path
        self.assertIn("openai_api_key", msg)
        self.assertTrue(
            ".env" in msg or "render" in msg or "environment" in msg,
            f"Message should mention how to fix it. Got: {ctx.exception}"
        )


class TestGetClientMissingPackage(unittest.TestCase):
    def setUp(self):
        _reset_client()

    def tearDown(self):
        _reset_client()
        # Restore openai in sys.modules if we removed it
        if "openai" not in sys.modules:
            try:
                importlib.import_module("openai")
            except ImportError:
                pass

    def test_missing_openai_package_raises_import_error(self):
        """get_client() must propagate ImportError when openai isn't installed."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            # Temporarily hide the openai module
            openai_backup = sys.modules.pop("openai", None)
            openai_submodules = {k: v for k, v in sys.modules.items() if k.startswith("openai")}
            for key in openai_submodules:
                sys.modules.pop(key, None)

            # Reload llm_client so it doesn't use the cached import
            import app.models.llm_client as mod
            mod._client = None

            try:
                with patch.dict(sys.modules, {"openai": None}):
                    with self.assertRaises((ImportError, ModuleNotFoundError)):
                        mod.get_client()
            finally:
                # Restore openai
                if openai_backup is not None:
                    sys.modules["openai"] = openai_backup
                for k, v in openai_submodules.items():
                    sys.modules[k] = v
                mod._client = None


class TestCallLlmSuccess(unittest.TestCase):
    def setUp(self):
        _reset_client()

    def tearDown(self):
        _reset_client()

    def test_returns_model_text(self):
        """call_llm() returns the content string from the API response."""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Paris is the capital of France."

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            with patch("app.models.llm_client._client", mock_client):
                from app.models.llm_client import call_llm
                result = call_llm("What is the capital of France?")

        self.assertEqual(result, "Paris is the capital of France.")

    def test_model_override_forwarded(self):
        """The model parameter must be forwarded to the API call."""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "response"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            with patch("app.models.llm_client._client", mock_client):
                from app.models.llm_client import call_llm
                call_llm("prompt", model="gpt-4")

        call_kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(call_kwargs.kwargs.get("model") or call_kwargs.args[0] if call_kwargs.args else call_kwargs.kwargs["model"], "gpt-4")

    def test_prompt_included_in_messages(self):
        """The prompt must appear as a user message in the API call."""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "ok"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            with patch("app.models.llm_client._client", mock_client):
                from app.models.llm_client import call_llm
                call_llm("What is 2+2?")

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        messages = call_kwargs["messages"]
        user_messages = [m for m in messages if m["role"] == "user"]
        self.assertTrue(any("2+2" in m["content"] for m in user_messages))


class TestCallLlmPropagatesExceptions(unittest.TestCase):
    """
    Critical: call_llm must NOT swallow exceptions into a string return value.
    The old bug caused /chat to return HTTP 200 with 'Error calling LLM: ...'
    instead of HTTP 500. The fix is to let exceptions propagate so the FastAPI
    route's exception handler can return a proper HTTP 500.
    """

    def setUp(self):
        _reset_client()

    def tearDown(self):
        _reset_client()

    def test_api_error_propagates_not_swallowed(self):
        """An OpenAI API error must raise, not return an error string."""
        import openai

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = openai.AuthenticationError(
            message="Incorrect API key",
            response=MagicMock(status_code=401, headers={}),
            body={"error": {"message": "Incorrect API key"}},
        )

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-bad-key"}):
            with patch("app.models.llm_client._client", mock_client):
                from app.models.llm_client import call_llm
                with self.assertRaises(openai.AuthenticationError):
                    call_llm("test")

    def test_missing_key_propagates_as_value_error(self):
        """Missing API key must raise ValueError, not return an error string."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("OPENAI_API_KEY", None)
            from app.models.llm_client import call_llm
            with self.assertRaises(ValueError):
                call_llm("test")

    def test_result_is_string_not_error_message(self):
        """On success, the return value must be the model response, not an error string."""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Hello!"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            with patch("app.models.llm_client._client", mock_client):
                from app.models.llm_client import call_llm
                result = call_llm("hi")

        self.assertFalse(
            result.startswith("Error calling LLM:"),
            f"Return value looks like the old error-string bug: {result!r}"
        )
        self.assertEqual(result, "Hello!")


class TestClientSingleton(unittest.TestCase):
    """get_client() must initialize the client only once."""

    def setUp(self):
        _reset_client()

    def tearDown(self):
        _reset_client()

    def test_singleton_initialized_once(self):
        """OpenAI() constructor is called at most once; subsequent get_client() calls
        return the cached instance without re-constructing.

        OpenAI is imported lazily *inside* get_client(), so we patch it at the
        package level (openai.OpenAI) rather than at the module-attribute level.
        """
        import app.models.llm_client as mod
        mod._client = None  # ensure clean slate

        mock_instance = MagicMock()

        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            with patch("openai.OpenAI", return_value=mock_instance) as MockOpenAI:
                from app.models.llm_client import get_client
                c1 = get_client()
                c2 = get_client()

        # Constructor called exactly once
        MockOpenAI.assert_called_once()
        # Both calls return the same object
        self.assertIs(c1, c2, "get_client() must return the same instance on every call")
        self.assertIs(c1, mock_instance)



if __name__ == "__main__":
    unittest.main()
