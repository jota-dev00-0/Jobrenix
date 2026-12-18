from __future__ import annotations

import hashlib
import math
from typing import Protocol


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
