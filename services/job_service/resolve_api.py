from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .manual import repository_for
from .repository import JobRepository
from .url_lookup import canonical_url, find_indexed_url

router = APIRouter(prefix="/v1/jobs")

BLOCKED = ("linkedin.com", "glassdoor.com", "gupy.io", "indeed.com")


class ResolveRequest(BaseModel):
    workspace_id: str = Field(min_length=1)
    url: str = Field(min_length=1)


@router.post("/resolve-url")
def resolve_url(
    payload: ResolveRequest,
    repository: Annotated[JobRepository, Depends(repository_for)],
):
    try:
        normalized = canonical_url(payload.url)
    except ValueError:
        return {"status": "blocked", "reason": "Use um link HTTPS público", "preview": None}
    host = normalized.split("/", 3)[2].split(":", 1)[0]
    if any(host == domain or host.endswith("." + domain) for domain in BLOCKED):
        return {
            "status": "blocked",
            "reason": "Cole a descrição da vaga deste site",
            "preview": None,
        }
    preview = find_indexed_url(repository, workspace_id=payload.workspace_id, url=normalized)
    if preview:
        return {"status": "indexed", "reason": None, "preview": preview}
    return {
        "status": "no_data",
        "reason": "Vaga não encontrada. Cole a descrição.",
        "preview": None,
    }
