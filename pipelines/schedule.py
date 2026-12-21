"""Keeps the catalog in step with the fictional market: one run per published day."""

import logging
import threading
from datetime import UTC, date, datetime, time, timedelta, timezone

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.models import EtlExecutionLog
from app.repositories.catalog import last_valid_run, recent_runs

from pipelines.extract.market import publish
from pipelines.runner import PipelineBusy, run_pipeline

logger = logging.getLogger("pipelines")
PANAMA = timezone(timedelta(hours=-5))  # no daylight saving time
RETRY_AFTER_FAILURE = timedelta(hours=1)
POLL_SECONDS = 600


def published_at(day: date) -> datetime:
    return datetime.combine(day, time(get_settings().market_publish_hour), PANAMA).astimezone(UTC)


def next_due_day(now: datetime) -> date | None:
    """The oldest published day not loaded yet, or ``None`` when up to date."""
    with get_session_factory()() as db:
        last = next(iter(recent_runs(db, limit=1)), None)
        valid = last_valid_run(db)
    if last and last.status == "FAILED" and now - (last.finished_at or now) < RETRY_AFTER_FAILURE:
        return None
    if valid:
        day = valid.started_at.astimezone(PANAMA).date() + timedelta(days=1)
    else:
        day = now.astimezone(PANAMA).date() - timedelta(days=get_settings().market_history_days)
    return day if published_at(day) <= now else None


def catch_up(trigger: str = "schedule", now: datetime | None = None) -> int:
    """Loads every published day that is missing, oldest first. Returns the runs made."""
    runs = 0
    while (day := next_due_day(now or datetime.now(UTC))) is not None:
        run_id = run_pipeline(trigger, publish(day), at=published_at(day))
        runs += 1
        with get_session_factory()() as db:
            if db.get(EtlExecutionLog, run_id).status == "FAILED":
                break
    return runs


def run_forever(stop: threading.Event) -> None:
    logger.info("scheduler_started")
    while not stop.is_set():
        try:
            if made := catch_up():
                logger.info("catalog_caught_up", extra={"runs": made})
        except PipelineBusy:
            logger.info("etl_skipped_already_running")
        except Exception:
            logger.exception("scheduler_error")
        stop.wait(POLL_SECONDS)
