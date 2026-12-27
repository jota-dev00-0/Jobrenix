from datetime import UTC, datetime, timedelta

from job_service.dates import normalize_date


def test_normalized_dates():
    collected = datetime(2026, 12, 26, 12, tzinfo=UTC)
    assert normalize_date("há 3 dias", collected_at=collected) == (
        collected - timedelta(days=3),
        "approximate",
    )
    assert normalize_date("2026-12-20T09:00:00+00:00", collected_at=collected) == (
        datetime(2026, 12, 20, 9, tzinfo=UTC),
        "exact",
    )
    assert normalize_date(None, collected_at=collected) == (None, None)


def test_publication_cutoff():
    from job_service.date_filter import filter_publication
    from job_service.models import Job

    now = datetime(2026, 12, 26, 12, tzinfo=UTC)

    def job(identity, published):
        return Job(
            id=identity,
            workspace_id="one",
            source="search",
            title="Dev",
            dedupe_key=identity,
            collected_at=now,
            published_at=published,
        )

    recent = job("recent", now - timedelta(days=6))
    old = job("old", now - timedelta(days=8))
    unknown = job("unknown", None)
    visible, discarded = filter_publication([recent, old, unknown], days=7, now=now)
    assert [item.id for item in visible] == ["recent", "unknown"]
    assert discarded == 1
    visible, discarded = filter_publication(
        [recent, old, unknown], days=7, hide_unknown=True, now=now
    )
    assert [item.id for item in visible] == ["recent"] and discarded == 2
    assert len(filter_publication([recent, old, unknown], days=None, now=now)[0]) == 3


def test_stored_search_order():
    from job_service.models import Job
    from job_service.order import order_jobs

    now = datetime(2026, 12, 26, 12, tzinfo=UTC)
    jobs = [
        Job(
            id="old",
            workspace_id="one",
            source="search",
            title="Old",
            dedupe_key="old",
            collected_at=now,
            published_at=now - timedelta(days=8),
        ),
        Job(
            id="new",
            workspace_id="one",
            source="search",
            title="New",
            dedupe_key="new",
            collected_at=now - timedelta(days=2),
            published_at=now - timedelta(days=1),
        ),
        Job(
            id="unknown",
            workspace_id="one",
            source="search",
            title="Unknown",
            dedupe_key="unknown",
            collected_at=now + timedelta(hours=1),
        ),
    ]
    assert [j.id for j in order_jobs(jobs, mode="recent")] == ["new", "old", "unknown"]
    assert [j.id for j in order_jobs(jobs, mode="collected")] == ["unknown", "old", "new"]
    assert [j.id for j in order_jobs(jobs, mode="relevance", coverage={"old": 1, "new": 1})] == [
        "new",
        "old",
        "unknown",
    ]
