from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class JobSearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    location: str | None = None
    seniority: str | None = None
    work_model: str | None = None
    technologies: list[str] = Field(default_factory=list)
    limit: int = 10


class JobSourceResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    source_url: HttpUrl
    title: str
    company: str | None = None
    location: str | None = None
    description: str | None = None
    posted_at: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


@dataclass
class SourceStatus:
    name: str
    configured: bool
    message: str | None = None


@dataclass
class SourceSearchOutcome:
    source: str
    results: list[JobSourceResult] = field(default_factory=list)
    error: str | None = None
    status: str = "success"  # success|error|skipped


class JobSource(Protocol):
    name: str

    def configured(self) -> bool: ...

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]: ...


SENSITIVE_PARAM_KEYS = {"api_key", "token", "secret", "authorization", "password", "cookie"}


def sanitize_parameters(params: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in params.items():
        if key.lower() in SENSITIVE_PARAM_KEYS:
            clean[key] = "***redacted***"
        else:
            clean[key] = value
    return clean


_API_PATH_KEY_RE = re.compile(r"(https?://[^\s/]+/api/)([^/?#\s]+)", re.IGNORECASE)
_API_QUERY_KEY_RE = re.compile(r"(api[_-]?key=)[^&\s]+", re.IGNORECASE)
_BEARER_TOKEN_RE = re.compile(r"(Bearer\s+)\S+", re.IGNORECASE)


def normalize_source_error(exc: Exception) -> str:
    name = exc.__class__.__name__
    message = str(exc).strip() or "unknown error"
    message = _API_PATH_KEY_RE.sub(r"\1<redacted>", message)
    message = _API_QUERY_KEY_RE.sub(r"\1<redacted>", message)
    message = _BEARER_TOKEN_RE.sub(r"\1<redacted>", message)
    message = message.replace("\n", " ")[:300]
    return f"{name}: {message}"


def run_source_search(source: JobSource, query: JobSearchQuery) -> SourceSearchOutcome:
    if not source.configured():
        return SourceSearchOutcome(
            source=source.name,
            results=[],
            error="source_not_configured",
            status="skipped",
        )
    try:
        results = source.search(query)
        return SourceSearchOutcome(source=source.name, results=results, status="success")
    except Exception as exc:  # adapter boundary
        return SourceSearchOutcome(
            source=source.name,
            results=[],
            error=normalize_source_error(exc),
            status="error",
        )
