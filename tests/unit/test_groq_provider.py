import httpx

from core.config import Settings
from infra.llm.provider import (
    FallbackLLMProvider,
    GroqLLMProvider,
    MockLLMProvider,
    build_llm,
)


def test_build_llm_falls_back_to_mock_without_groq_key() -> None:
    provider = build_llm(Settings(llm_provider="groq", groq_api_key=None))
    assert isinstance(provider, MockLLMProvider)


def test_build_llm_uses_groq_when_key_is_present() -> None:
    provider = build_llm(Settings(llm_provider="groq", groq_api_key="gkey"))
    assert isinstance(provider, GroqLLMProvider)
    assert provider.model == "openai/gpt-oss-20b"


def test_fallback_provider_uses_local_payload_on_groq_error() -> None:
    class BrokenProvider:
        def generate_structured(self, *, prompt: str, schema: dict) -> dict:
            raise RuntimeError("rate limited")

    provider = FallbackLLMProvider(BrokenProvider(), {"fallback": True})
    assert provider.generate_structured(prompt="x", schema={}) == {"fallback": True}


def test_groq_structured_output_parses_json() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/openai/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer gkey"
        body = request.read().decode()
        assert "openai/gpt-oss-120b" in body
        assert '"type":"json_object"' in body
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": '```json\n{"answer": "ok"}\n```'}}
                ]
            },
        )

    provider = GroqLLMProvider(
        "gkey",
        model="openai/gpt-oss-120b",
        transport=httpx.MockTransport(handler),
    )
    result = provider.generate_structured(
        prompt="Return ok",
        schema={"type": "object", "properties": {"answer": {"type": "string"}}},
    )
    assert result == {"answer": "ok"}
    assert "Return ok" in provider.prompts[0]
