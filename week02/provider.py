"""Week 2 multi-model chat backend.

The default mode is deterministic MOCK mode. OpenAI and Gemini adapters are
optional and require an explicit provider choice plus an environment variable.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, field
from typing import Any


MAX_PROMPT_LENGTH = 2_000
MAX_HISTORY_TURNS = 5


class ChatBackendError(Exception):
    """Base class for expected backend failures."""


class ConfigurationError(ChatBackendError):
    pass


class PromptError(ChatBackendError):
    pass


class ProviderRequestError(ChatBackendError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class ChatResult:
    text: str
    provider: str
    mode: str
    status: str = "ok"
    usage: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "provider": self.provider,
            "mode": self.mode,
            "status": self.status,
            "usage": self.usage,
        }


def validate_prompt(prompt: str) -> str:
    if not isinstance(prompt, str) or not prompt.strip():
        raise PromptError("prompt must be nonempty text")
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise PromptError(f"prompt exceeds {MAX_PROMPT_LENGTH} characters")
    return prompt.strip()


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_million: float = 1.0,
    output_price_per_million: float = 3.0,
) -> float:
    """Illustrative cost only; values are not provider prices."""
    if min(input_tokens, output_tokens) < 0:
        raise ValueError("token counts cannot be negative")
    return (
        input_tokens * input_price_per_million
        + output_tokens * output_price_per_million
    ) / 1_000_000


def classify_provider_error(status_code: int | None) -> dict[str, Any]:
    if status_code == 401:
        return {"category": "credential_error", "retry": False}
    if status_code == 429:
        return {"category": "rate_limit", "retry": True}
    if status_code == 503:
        return {"category": "service_unavailable", "retry": True}
    return {"category": "unknown_provider_error", "retry": False}


@dataclass
class Conversation:
    """A bounded, independent conversation history of user/assistant turns."""

    max_turns: int = MAX_HISTORY_TURNS
    messages: list[dict[str, str]] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be user or assistant")
        self.messages.append({"role": role, "content": content})
        self.messages = self.messages[-(self.max_turns * 2) :]

    def add_exchange(self, user_text: str, assistant_text: str) -> None:
        self.add("user", user_text)
        self.add("assistant", assistant_text)


class MockProvider:
    name = "mock"
    mode = "MOCK"

    def complete(self, prompt: str) -> ChatResult:
        prompt = validate_prompt(prompt)
        if prompt == "__EMPTY_RESPONSE__":
            return ChatResult("", self.name, self.mode, status="empty")
        if prompt == "__TIMEOUT__":
            raise TimeoutError("simulated provider timeout")
        if prompt.startswith("__ERROR_"):
            try:
                status = int(prompt.removeprefix("__ERROR_"))
            except ValueError as error:
                raise ProviderRequestError("invalid simulated error") from error
            raise ProviderRequestError(
                f"simulated provider error {status}", status_code=status
            )

        text = f"MOCK response: {prompt}"
        return ChatResult(
            text=text,
            provider=self.name,
            mode=self.mode,
            usage={"input_tokens": len(prompt.split()), "output_tokens": len(text.split())},
        )


class OpenAIProvider:
    name = "openai"
    mode = "REAL"

    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ConfigurationError("OPENAI_API_KEY is not configured")
        self.api_key = api_key
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def complete(self, prompt: str) -> ChatResult:
        prompt = validate_prompt(prompt)
        try:
            from openai import OpenAI
        except ImportError as error:
            raise ConfigurationError(
                "OpenAI SDK is not installed; install it only for REAL mode"
            ) from error

        client = OpenAI(api_key=self.api_key)
        try:
            response = client.responses.create(model=self.model, input=prompt)
            text = getattr(response, "output_text", "") or ""
        except Exception as error:
            raise ProviderRequestError(f"OpenAI request failed: {error}") from error
        if not text.strip():
            return ChatResult("", self.name, self.mode, status="empty")
        return ChatResult(text.strip(), self.name, self.mode)


class GeminiProvider:
    name = "gemini"
    mode = "REAL"

    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ConfigurationError("GEMINI_API_KEY is not configured")
        self.api_key = api_key
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    def complete(self, prompt: str) -> ChatResult:
        prompt = validate_prompt(prompt)
        try:
            from google import genai
        except ImportError as error:
            raise ConfigurationError(
                "Google Gen AI SDK is not installed; install it only for REAL mode"
            ) from error

        client = genai.Client(api_key=self.api_key)
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            text = getattr(response, "text", "") or ""
        except Exception as error:
            raise ProviderRequestError(f"Gemini request failed: {error}") from error
        if not text.strip():
            return ChatResult("", self.name, self.mode, status="empty")
        return ChatResult(text.strip(), self.name, self.mode)


def create_provider(name: str):
    normalized = name.strip().casefold()
    providers = {
        "mock": MockProvider,
        "openai": OpenAIProvider,
        "gemini": GeminiProvider,
    }
    if normalized not in providers:
        raise ConfigurationError(
            f"unknown provider '{name}'; choose mock, openai, or gemini"
        )
    return providers[normalized]()


def safe_chat(provider_name: str, prompt: str) -> dict[str, Any]:
    try:
        result = create_provider(provider_name).complete(prompt)
        return {"ok": True, "result": result.as_dict()}
    except (ChatBackendError, TimeoutError) as error:
        return {"ok": False, "error": str(error), "type": type(error).__name__}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the multi-model chat backend")
    parser.add_argument("--provider", default="mock", choices=["mock", "openai", "gemini"])
    parser.add_argument("prompt", nargs="?")
    args = parser.parse_args()

    if args.prompt is not None:
        print(json.dumps(safe_chat(args.provider, args.prompt), indent=2))
        return

    print(f"Interactive chat ({args.provider}); type 'exit' to quit.")
    while True:
        try:
            prompt = input("> ")
        except EOFError:
            print()
            break
        if prompt.casefold().strip() in {"exit", "quit"}:
            break
        print(json.dumps(safe_chat(args.provider, prompt), indent=2))


if __name__ == "__main__":
    main()
