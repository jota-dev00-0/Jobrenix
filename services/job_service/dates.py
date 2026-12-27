import re
from datetime import UTC, datetime, timedelta


def normalize_date(
    value: str | None, *, collected_at: datetime
) -> tuple[datetime | None, str | None]:
    if not value:
        return None, None
    try:
        result = datetime.fromisoformat(value.strip())
        return result.astimezone(UTC) if result.tzinfo else result.replace(tzinfo=UTC), "exact"
    except ValueError:
        pass
    match = re.fullmatch(
        r"(?:há\s+)?(\d+)\s+(hora|horas|dia|dias|semana|semanas)(?:\s+ago)?",
        value.strip().casefold(),
    )
    if not match:
        return None, None
    number, unit = int(match[1]), match[2]
    hours = number * (168 if unit.startswith("semana") else 24 if unit.startswith("dia") else 1)
    return collected_at.astimezone(UTC) - timedelta(hours=hours), "approximate"
