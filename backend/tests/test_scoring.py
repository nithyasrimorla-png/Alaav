from datetime import datetime, timezone

from app.domain.models import Operation, Report
from app.domain.scoring import priority_score


def test_priority_fixtures():
    operation = Operation(id="op", name="Test", temp_c=4.0, wind_kmh=0.0)
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    r1 = Report("r1", 28.61, 77.23, "R1", 12, 5, 2, 0, "none",
                reported_at="2026-12-14T09:00:00+00:00")
    r2 = Report("r2", 28.61, 77.23, "R2", 6, 0, 4, 1, "none",
                reported_at="2026-12-14T07:00:00+00:00")
    assert abs(priority_score(r1, operation, now).total - 56.3) < 0.1
    assert abs(priority_score(r2, operation, now).total - 67.3) < 0.1
