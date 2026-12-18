from __future__ import annotations

from datetime import UTC, datetime

from domain.enums import JobVerificationStatus


def classify_job_status(
    *, posted_at: str | None, explicit_status: str | None = None
) -> JobVerificationStatus:
    if explicit_status:
        normalized = explicit_status.strip().lower()
        if normalized in {"expired", "closed", "inactive"}:
            return JobVerificationStatus.EXPIRED
        if normalized in {"active", "open"}:
            # still only active when we have some evidence
            if posted_at:
                return JobVerificationStatus.ACTIVE
            return JobVerificationStatus.UNVERIFIED
    if not posted_at:
        return JobVerificationStatus.UNVERIFIED
    try:
        dt = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
    except ValueError:
        return JobVerificationStatus.UNVERIFIED
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    age_days = (datetime.now(UTC) - dt).days
    if age_days > 60:
        return JobVerificationStatus.EXPIRED
    return JobVerificationStatus.ACTIVE
