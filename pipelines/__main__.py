"""Command line: ``python -m pipelines run | schedule | seed-synthetic``."""

import argparse
import logging
import sys
import time
from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.logging import configure_logging
from app.models import EtlExecutionLog
from app.repositories.catalog import last_valid_run, recent_runs

from pipelines.runner import PipelineBusy, run_pipeline
from pipelines.sample import seed_synthetic

logger = logging.getLogger("pipelines")
POLL_SECONDS = 60
RETRY_AFTER_FAILURE = timedelta(hours=1)


def is_due(now: datetime) -> bool:
    """Due when the catalog is older than the interval, at most once an hour after failures."""
    with get_session_factory()() as db:
        last = next(iter(recent_runs(db, limit=1)), None)
        valid = last_valid_run(db)
    if valid and valid.data_source == "synthetic":
        return False  # never mix real vehicles into a demo database
    if last and now - last.started_at < RETRY_AFTER_FAILURE:
        return False
    interval = timedelta(hours=get_settings().etl_interval_hours)
    return valid is None or now - valid.started_at >= interval


def schedule() -> None:
    logger.info("scheduler_started", extra={"interval_hours": get_settings().etl_interval_hours})
    while True:
        try:
            if is_due(datetime.now(UTC)):
                run_pipeline(trigger="schedule")
        except PipelineBusy:
            logger.info("etl_skipped_already_running")
        except Exception:
            logger.exception("scheduler_error")
        time.sleep(POLL_SECONDS)


def main() -> int:
    parser = argparse.ArgumentParser(prog="pipelines")
    parser.add_argument("command", choices=["run", "schedule", "seed-synthetic"])
    command = parser.parse_args().command
    configure_logging(get_settings().log_level)
    if command == "schedule":
        schedule()
    try:
        run_id = seed_synthetic() if command == "seed-synthetic" else run_pipeline()
    except PipelineBusy:
        logger.error("etl_already_running")
        return 3
    with get_session_factory()() as db:
        status = db.get(EtlExecutionLog, run_id).status
    return {"SUCCESS": 0, "PARTIAL": 2}.get(status, 1)


if __name__ == "__main__":
    sys.exit(main())
