from collections.abc import Sequence
from datetime import datetime, timedelta

from app.models import EtlExecutionLog
from app.schemas.analytics import RefreshState


def refresh_state(
    runs: Sequence[EtlExecutionLog],
    updated_at: datetime | None,
    now: datetime,
    interval: timedelta,
) -> RefreshState:
    """Health of the catalog, given the recent runs (newest first) and its last valid refresh."""
    # A run cut short because the server stopped says nothing about the data.
    last = next((r for r in runs if r.status != "RUNNING" and r.message != "Interrupted"), None)
    if last and last.status == "FAILED":
        return "failed"
    if updated_at is None:
        return "pending"
    if now - updated_at > 2 * interval:
        return "stale"
    return "partial" if last and last.status == "PARTIAL" else "ok"
