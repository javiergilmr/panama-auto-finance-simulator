from collections.abc import Sequence
from datetime import datetime, timedelta

from app.models import EtlExecutionLog
from app.schemas.analytics import FailureCause, RefreshState

# The pipeline stores failures as "ExceptionName: detail".
_CAUSES: dict[str, FailureCause] = {
    "SourceError": "unreachable",
    "AccessDenied": "denied",
    "SourceStructureError": "layout",
}


def refresh_state(
    runs: Sequence[EtlExecutionLog],
    updated_at: datetime | None,
    now: datetime,
    interval: timedelta,
) -> tuple[RefreshState, FailureCause | None]:
    """Health of the catalog, given the recent runs (newest first) and its last valid refresh."""
    # A run cut short because the computer was turned off says nothing about the source.
    last = next((r for r in runs if r.status != "RUNNING" and r.message != "Interrupted"), None)
    if last and last.status == "FAILED":
        return "failed", _CAUSES.get((last.message or "").split(":")[0], "other")
    if updated_at is None:
        return "pending", None
    if now - updated_at > 2 * interval:
        return "stale", None
    return ("partial" if last and last.status == "PARTIAL" else "ok"), None
