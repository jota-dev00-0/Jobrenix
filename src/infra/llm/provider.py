from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from core.config import Settings, load_settings


class LLMProvider(Protocol):
    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]: ...


class MockLLMProvider:
    def __init__(self, payload: dict[str, Any] | None = None):
        self.payload = payload or {}
        self.prompts: list[str] = []

    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.prompts.append(prompt)
        return self.payload


class GroqLLMProvider:
    def __init__(
        self,
        api_key: str,
        *,
        model: str = "openai/gpt-oss-20b",
        base_url: str = "https://api.groq.com/openai/v1",
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._transport = transport
        self.prompts: list[str] = []

    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.prompts.append(prompt)
        system_prompt = (
            "You are a precise career-document generator. "
            "Return only valid JSON that matches the provided JSON schema. "
            "Do not include markdown fences or explanatory text."
        )
        user_prompt = (
            f"JSON schema:\n{json.dumps(schema, ensure_ascii=False)}\n\n"
            f"Task:\n{prompt}"
        )
        with httpx.Client(timeout=self.timeout_seconds, transport=self._transport) as client:
            resp = client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.1,
                    "max_completion_tokens": 4000,
                },
            )
            resp.raise_for_status()
        payload = resp.json()
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Groq response did not contain a message") from exc
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Groq response did not contain JSON content")
        cleaned = content.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```", 2)[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
            cleaned = cleaned.strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Groq response was not valid JSON") from exc
        if not isinstance(parsed, dict):
            raise RuntimeError("Groq response JSON must be an object")
        return parsed


class FallbackLLMProvider:
    def __init__(self, primary: LLMProvider, fallback: dict[str, Any]):
        self.primary = primary
        self.fallback = fallback

    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.primary.generate_structured(prompt=prompt, schema=schema)
        except Exception:
            return dict(self.fallback)


def build_llm(
    settings: Settings | None = None,
    *,
    mock_payload: dict[str, Any] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> LLMProvider:
    config = settings or load_settings()
    if config.llm_provider.lower() == "groq" and config.groq_api_key:
        provider: LLMProvider = GroqLLMProvider(
            config.groq_api_key,
            model=config.groq_model,
            base_url=config.groq_base_url,
            timeout_seconds=config.groq_timeout_seconds,
            transport=transport,
        )
        if mock_payload is not None:
            return FallbackLLMProvider(provider, mock_payload)
        return provider
    return MockLLMProvider(payload=mock_payload)
