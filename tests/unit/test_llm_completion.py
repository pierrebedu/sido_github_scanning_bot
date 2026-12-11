from unittest.mock import MagicMock, patch

import pytest

from sido_bot.config import Settings
from sido_bot.modules.llm.completion import complete, litellm_model_and_kwargs


def test_litellm_model_ollama() -> None:
    settings = Settings(
        github_token="t",
        github_username="u",
        github_org="o",
        github_team_slug="team",
        llm_provider="ollama",
        ollama_model="llama3.2",
        ollama_base_url="http://localhost:11434",
    )
    model, kwargs = litellm_model_and_kwargs(settings)
    assert model == "ollama/llama3.2"
    assert kwargs["api_base"] == "http://localhost:11434/"


def test_litellm_model_openai() -> None:
    from pydantic import SecretStr

    settings = Settings(
        github_token="t",
        github_username="u",
        github_org="o",
        github_team_slug="team",
        llm_provider="openai",
        openai_api_key=SecretStr("sk-test"),
        openai_model="gpt-4o-mini",
    )
    model, kwargs = litellm_model_and_kwargs(settings)
    assert model == "gpt-4o-mini"
    assert kwargs["api_key"] == "sk-test"


def test_litellm_model_openai_missing_key() -> None:
    settings = Settings(
        github_token="t",
        github_username="u",
        github_org="o",
        github_team_slug="team",
        llm_provider="openai",
        openai_api_key=None,
    )
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        litellm_model_and_kwargs(settings)


@patch("sido_bot.modules.llm.completion.completion")
def test_complete_returns_assistant_text(mock_completion: MagicMock) -> None:
    mock_completion.return_value = MagicMock(
        choices=[MagicMock(message=MagicMock(content="oui"))]
    )
    settings = Settings(
        github_token="t",
        github_username="u",
        github_org="o",
        github_team_slug="team",
        llm_provider="ollama",
        ollama_model="llama3.2",
        ollama_base_url="http://localhost:11434",
    )
    out = complete(settings, [{"role": "user", "content": "test"}])
    assert out == "oui"
    mock_completion.assert_called_once()
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs["model"] == "ollama/llama3.2"
