from __future__ import annotations

from typing import Any, Protocol


class LLMProvider(Protocol):
    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]: ...


class MockLLMProvider:
    def __init__(self, payload: dict[str, Any] | None = None):
        self.payload = payload or {}
        self.prompts: list[str] = []

    def generate_structured(self, *, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.prompts.append(prompt)
        return self.payload
