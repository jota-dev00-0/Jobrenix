from __future__ import annotations

import hashlib
import math
from functools import lru_cache
from typing import Protocol

from core.config import Settings, load_settings


class EmbeddingProvider(Protocol):
    dimension: int

    def embed(self, text: str) -> list[float]: ...


class LocalHashEmbeddingProvider:
    dimension = 64

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        normalized = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
        tokens = [t for t in normalized.split() if t]
        if not tokens:
            return vec
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = digest[0] % self.dimension
            sign = 1.0 if digest[1] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class FastEmbedProvider:
    def __init__(
        self, model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    ):
        self.model_name = model_name
        self._model = _load_fastembed_model(model_name)
        probe = next(self._model.embed(["dimension probe"]))
        self.dimension = len(probe)

    def embed(self, text: str) -> list[float]:
        values = [float(v) for v in next(self._model.embed([text or ""]))]
        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]


@lru_cache(maxsize=4)
def _load_fastembed_model(model_name: str):
    try:
        from fastembed import TextEmbedding
    except ModuleNotFoundError as exc:  # pragma: no cover - depends on local env
        raise RuntimeError(
            "fastembed is required for EMBEDDING_PROVIDER=fastembed. "
            "Install dependencies with `pip install -e '.[dev]'`."
        ) from exc
    return TextEmbedding(model_name=model_name)


def build_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    config = settings or load_settings()
    provider = config.embedding_provider.lower().strip()
    if provider in {"local", "hash", "local-hash", "mock"}:
        return LocalHashEmbeddingProvider()
    if provider == "fastembed":
        return FastEmbedProvider(model_name=config.embedding_model)
    raise ValueError(f"Unsupported embedding provider: {config.embedding_provider}")
