import pytest

from ai.llm import LLMError, complete


def test_missing_api_key_gives_a_clear_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(LLMError, match="GEMINI_API_KEY is not set, so only the cached sample"):
        complete("hello")
