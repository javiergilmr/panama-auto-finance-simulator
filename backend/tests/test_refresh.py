from datetime import UTC, datetime, timedelta

import pytest
from app.models import EtlExecutionLog
from app.services.refresh import refresh_state

NOW = datetime(2026, 12, 20, 12, tzinfo=UTC)
DAY = timedelta(days=1)
FRESH, OLD = NOW - timedelta(hours=1), NOW - timedelta(days=3)


def run(status, message=None):
    return EtlExecutionLog(status=status, message=message)


OK, RUNNING, FAILED = run("SUCCESS"), run("RUNNING"), run("FAILED", "ValueError: x")


@pytest.mark.parametrize(
    ("runs", "updated_at", "expected"),
    [
        ([], None, "pending"),
        ([RUNNING], None, "pending"),
        ([OK], FRESH, "ok"),
        ([RUNNING, OK], FRESH, "ok"),
        ([run("PARTIAL"), OK], FRESH, "partial"),
        ([OK], OLD, "stale"),
        # The first failure is reported even though the catalog is still recent.
        ([FAILED, OK], FRESH, "failed"),
        ([RUNNING, FAILED, OK], FRESH, "failed"),
        ([FAILED], None, "failed"),
        ([OK, FAILED], FRESH, "ok"),
        # Stopping the server is not a problem with the data.
        ([run("FAILED", "Interrupted"), OK], FRESH, "ok"),
        ([RUNNING, run("FAILED", "Interrupted"), FAILED], FRESH, "failed"),
    ],
)
def test_refresh_state(runs, updated_at, expected):
    assert refresh_state(runs, updated_at, NOW, DAY) == expected
