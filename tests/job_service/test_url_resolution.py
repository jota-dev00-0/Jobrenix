from datetime import UTC, datetime

from job_service.models import Job
from job_service.url_lookup import find_indexed_url


def test_indexed_url_preview(repository):
    repository.save(
        Job(
            id="existing",
            workspace_id="one",
            source="search",
            title="Dev",
            company="Example",
            description="Python",
            collected_at=datetime.now(UTC),
            dedupe_key="existing",
            source_url="https://example.org/job",
        )
    )
    preview = find_indexed_url(
        repository, workspace_id="one", url="https://EXAMPLE.org/job/#details"
    )
    assert preview["id"] == "existing"
    assert preview["description"] == "Python"
    assert find_indexed_url(repository, workspace_id="other", url="https://example.org/job") is None
    assert len(repository.list_jobs(workspace_id="one")) == 1
