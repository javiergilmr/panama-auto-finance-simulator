from datetime import UTC, datetime, timedelta

import pytest
from app.models import EtlExecutionLog
from app.services.refresh import refresh_state

NOW = datetime(2026, 12, 20, 12, tzinfo=UTC)
DAY = timedelta(days=1)
FRESH, OLD = NOW - timedelta(hours=1), NOW - timedelta(days=3)


def run(status, message=None):
    return EtlExecutionLog(status=status, message=message)


OK, RUNNING = run("SUCCESS"), run("RUNNING")
DOWN = run("FAILED", "SourceError: The source answered 404 for https://x")


@pytest.mark.parametrize(
    ("runs", "updated_at", "expected"),
    [
        ([], None, ("pending", None)),
        ([RUNNING], None, ("pending", None)),
        ([OK], FRESH, ("ok", None)),
        ([RUNNING, OK], FRESH, ("ok", None)),
        ([run("PARTIAL"), OK], FRESH, ("partial", None)),
        ([OK], OLD, ("stale", None)),
        # The first failure is reported even though the catalog is still recent.
        ([DOWN, OK], FRESH, ("failed", "unreachable")),
        ([RUNNING, DOWN, OK], FRESH, ("failed", "unreachable")),
        ([DOWN], None, ("failed", "unreachable")),
        ([OK, DOWN], FRESH, ("ok", None)),
        ([run("FAILED", "AccessDenied: 403"), OK], FRESH, ("failed", "denied")),
        ([run("FAILED", "SourceStructureError: x"), OK], FRESH, ("failed", "layout")),
        ([run("FAILED", "KeyError: 'x'"), OK], FRESH, ("failed", "other")),
        # Turning the computer off is not a problem with the source.
        ([run("FAILED", "Interrupted"), OK], FRESH, ("ok", None)),
        ([RUNNING, run("FAILED", "Interrupted"), DOWN], FRESH, ("failed", "unreachable")),
    ],
)
def test_refresh_state(runs, updated_at, expected):
    assert refresh_state(runs, updated_at, NOW, DAY) == expected
