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
