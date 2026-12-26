from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    source: str
    source_url: HttpUrl | None = None
    collected_at: datetime
    title: str
    company: str | None = None
    location: str | None = None
    description: str | None = None
    requirements: list[str] = Field(default_factory=list)
    status: str = "unverified"
    dedupe_key: str
    raw_metadata: dict[str, Any] = Field(default_factory=dict)
    publisher: str | None = None
    published_at: datetime | None = None
    date_precision: Literal["exact", "approximate", "updated"] | None = None
    apply_url: str | None = None
    analysis_json: dict[str, Any] | None = None
