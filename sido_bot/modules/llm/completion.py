"""Appels LLM via LiteLLM ; le provider (Ollama / OpenAI) vient de Settings (.env)."""

from __future__ import annotations

from typing import Any

import structlog
from litellm import completion

from sido_bot.config import Settings

log = structlog.get_logger(__name__)

Message = dict[str, str]


def litellm_model_and_kwargs(settings: Settings) -> tuple[str, dict[str, Any]]:
    """Mappe LLM_PROVIDER → model LiteLLM + kwargs (api_base / api_key)."""
    if settings.llm_provider == "ollama":
        return f"ollama/{settings.ollama_model}", {
            "api_base": str(settings.ollama_base_url),
        }

    if settings.openai_api_key is None:
        raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")

    return settings.openai_model, {
        "api_key": settings.openai_api_key.get_secret_value(),
    }


def complete(
    settings: Settings,
    messages: list[Message],
    *,
    temperature: float = 0.2,
    max_tokens: int | None = 4096,
) -> str:
    """Envoie messages au modèle configuré ; retourne le contenu texte de la réponse."""
    model, provider_kwargs = litellm_model_and_kwargs(settings)
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        **provider_kwargs,
    }
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens

    input_chars = sum(len(m.get("content", "")) for m in messages)
    log.info(
        "llm.complete.start",
        model=model,
        message_count=len(messages),
        input_chars=input_chars,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    response = completion(**kwargs)
    content = response.choices[0].message.content
    if content is None:
        log.error("llm.complete.empty_response", model=model)
        raise RuntimeError("LLM returned empty content")
    log.info("llm.complete.done", model=model, response_chars=len(content))
    return str(content)


def complete_prompt(
    settings: Settings,
    user_prompt: str,
    *,
    system_prompt: str | None = None,
    temperature: float = 0.2,
    max_tokens: int | None = 4096,
) -> str:
    messages: list[Message] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})
    log.debug(
        "llm.complete_prompt",
        has_system=system_prompt is not None,
        user_prompt_chars=len(user_prompt),
    )
    return complete(
        settings,
        messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )


if __name__ == "__main__":
    #   python -m sido_bot.modules.llm.completion
    #
    #   .env → Settings (LLM_PROVIDER, Ollama ou OpenAI) → complete_prompt
    from sido_bot.log_config import configure_logging

    configure_logging()
    settings = Settings()
    model, _ = litellm_model_and_kwargs(settings)
    log.info("llm.main", provider=settings.llm_provider, model=model)
    print(f"Provider: {settings.llm_provider}  model: {model}\n")

    reply = complete_prompt(
        settings,
        "Réponds en une phrase : quel provider LLM utilises-tu ?",
        system_prompt="Tu es un assistant de test pour sido-bot.",
        max_tokens=256,
    )
    print(reply)
