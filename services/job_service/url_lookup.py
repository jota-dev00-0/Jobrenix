from urllib.parse import urlsplit, urlunsplit

from .repository import JobRepository


def canonical_url(value: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Use um link HTTPS público")
    host = parsed.hostname.casefold()
    if parsed.port and parsed.port != 443:
        host = f"{host}:{parsed.port}"
    return urlunsplit(("https", host, parsed.path.rstrip("/") or "/", parsed.query, ""))


def find_indexed_url(repository: JobRepository, *, workspace_id: str, url: str) -> dict | None:
    target = canonical_url(url)
    for job in repository.list_jobs(workspace_id=workspace_id):
        if job.source_url and canonical_url(str(job.source_url)) == target:
            return job.model_dump(mode="json")
    return None
