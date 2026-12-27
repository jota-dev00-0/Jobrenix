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
