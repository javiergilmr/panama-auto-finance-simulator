"""Orchestrates one catalog refresh and records it in ``etl_execution_logs``."""

import json
import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from app.core.config import Settings, get_settings
from app.core.database import get_engine, get_session_factory
from app.models import EtlDataQualityError, EtlExecutionLog, Vehicle
from app.repositories.catalog import last_valid_run
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from pipelines.extract.catalog import ExtractionResult, extract_catalog
from pipelines.extract.client import PoliteClient
from pipelines.extract.parser import RawVehicle, SourceStructureError
from pipelines.load.loader import active_count, deactivate_missing, load_vehicles, mark_seen
from pipelines.transform.normalize import VehicleRecord, transform
from pipelines.validation.issues import Issue
from pipelines.validation.rules import find_lookalikes, validate

logger = logging.getLogger(__name__)

LOCK_ID = 7_265_001
MAX_REJECTED_RATIO = 0.5
SNAPSHOTS_TO_KEEP = 30


class PipelineBusy(Exception):
    """Another refresh holds the lock."""


@contextmanager
def _exclusive() -> Iterator[None]:
    """Session-level advisory lock: released even if the process dies."""
    with get_engine().connect() as conn:
        conn = conn.execution_options(isolation_level="AUTOCOMMIT")
        if not conn.scalar(text("SELECT pg_try_advisory_lock(:id)"), {"id": LOCK_ID}):
            raise PipelineBusy
        try:
            yield
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": LOCK_ID})


def is_running() -> bool:
    try:
        with _exclusive():
            return False
    except PipelineBusy:
        return True


def _refuse_demo_database(db: Session) -> None:
    valid = last_valid_run(db)
    if valid and valid.data_source == "synthetic":
        raise RuntimeError("This database holds synthetic data; use a clean one for real data")


def _extract(
    settings: Settings,
    db: Session,
    run: EtlExecutionLog,
    transport: httpx.BaseTransport | None,
    sleep: Callable[[float], None] | None,
) -> ExtractionResult:
    fresh_after = datetime.now(UTC) - timedelta(days=settings.etl_detail_ttl_days)
    stmt = select(Vehicle.source_slug).where(Vehicle.detail_extracted_at > fresh_after)
    fresh = set(db.scalars(stmt))
    db.commit()  # do not hold a transaction open during the slow HTTP phase
    client = PoliteClient(
        settings.source_url,
        settings.etl_request_delay_seconds,
        settings.etl_timeout_seconds,
        settings.etl_max_attempts,
        transport,
        **({"sleep": sleep} if sleep else {}),
    )
    with client:
        result = extract_catalog(
            client,
            settings.source_url,
            settings.etl_max_listing_passes,
            needs_detail=lambda v: v.slug not in fresh,
        )
    run.request_count = client.request_count
    return result


def run_pipeline(
    trigger: str = "manual",
    *,
    transport: httpx.BaseTransport | None = None,
    sleep: Callable[[float], None] | None = None,
    synthetic: list[RawVehicle] | None = None,
) -> int:
    """Refresh the catalog and return the run id. Failures are logged, not raised."""
    settings = get_settings()
    with _exclusive(), get_session_factory()() as db:
        # Holding the lock proves that any run still marked RUNNING was interrupted.
        db.execute(
            update(EtlExecutionLog)
            .where(EtlExecutionLog.status == "RUNNING")
            .values(status="FAILED", finished_at=datetime.now(UTC), message="Interrupted")
        )
        run = EtlExecutionLog(
            status="RUNNING",
            trigger=trigger,
            data_source="bgeneral" if synthetic is None else "synthetic",
            source_url=settings.source_url if synthetic is None else "data/sample",
            started_at=datetime.now(UTC),
        )
        db.add(run)
        db.commit()
        run_id = run.run_id
        logger.info("etl_started", extra={"run_id": run_id, "trigger": trigger})
        try:
            if synthetic is None:
                _refuse_demo_database(db)
                result = _extract(settings, db, run, transport, sleep)
            else:
                result = ExtractionResult(synthetic, len(synthetic), complete=True)
            _process(db, settings, run, result)
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.exception("etl_failed", extra={"run_id": run_id})
            run = db.get(EtlExecutionLog, run_id)
            run.status = "FAILED"
            run.message = f"{type(exc).__name__}: {exc}"[:1000]
            run.finished_at = datetime.now(UTC)
            db.commit()
        logger.info(
            "etl_finished",
            extra={"run_id": run_id, "status": run.status, "loaded": run.loaded_count},
        )
        return run_id


def _process(
    db: Session, settings: Settings, run: EtlExecutionLog, result: ExtractionResult
) -> None:
    now = datetime.now(UTC)
    issues = list(result.issues)
    valid: list[VehicleRecord] = []
    for raw in result.vehicles:
        record = transform(raw, settings.store_image_urls)
        found = validate(record)
        issues += found
        if not any(i.severity == "ERROR" for i in found):
            valid.append(record)

    total = len(result.vehicles)
    rejected = total - len(valid)
    if total == 0:
        raise SourceStructureError("The source returned no vehicles; keeping the last catalog")
    if rejected / total > MAX_REJECTED_RATIO:
        raise SourceStructureError(
            f"{rejected} of {total} records are invalid; the source layout probably changed"
        )

    issues += find_lookalikes(valid)
    previously_active = active_count(db)
    stats, load_issues = load_vehicles(db, valid, run.run_id, now)
    issues += load_issues

    seen = [v.slug for v in result.vehicles]
    mark_seen(db, seen, now)
    complete = result.complete
    if complete and total < previously_active * settings.etl_min_active_ratio:
        complete = False
        issues.append(
            Issue.error(
                "suspicious_drop",
                f"Only {total} vehicles against {previously_active} active ones. "
                "No vehicle was deactivated.",
            )
        )
    if complete:
        stats.deactivated = deactivate_missing(db, seen)

    db.add_all(
        EtlDataQualityError(
            run_id=run.run_id,
            source_slug=i.slug,
            rule=i.rule,
            severity=i.severity,
            field=i.field,
            raw_value=i.value[:300] if i.value else None,
            message=i.message,
            created_at=now,
        )
        for i in issues
    )
    run.status = "SUCCESS" if complete else "PARTIAL"
    run.message = None if complete else "Incomplete extraction; see data quality errors."
    run.expected_count = result.expected_count
    run.extracted_count = total
    run.loaded_count = stats.loaded
    run.rejected_count = rejected
    run.new_count = stats.new
    run.price_change_count = stats.price_changes
    run.deactivated_count = stats.deactivated
    run.finished_at = datetime.now(UTC)
    _write_snapshots(Path(settings.data_dir), run.run_id, result.vehicles, valid)


def _write_snapshots(
    data_dir: Path, run_id: int, raw: list[RawVehicle], valid: list[VehicleRecord]
) -> None:
    """Parsed records for debugging. Best effort: a read-only disk must not fail the run."""
    processed = [{k: v for k, v in asdict(r).items() if k != "raw"} for r in valid]
    try:
        for folder, rows in (("raw", [asdict(v) for v in raw]), ("processed", processed)):
            target = data_dir / folder
            target.mkdir(parents=True, exist_ok=True)
            content = json.dumps(rows, ensure_ascii=False, indent=1, default=str)
            (target / f"run-{run_id:06d}.json").write_text(content, encoding="utf-8")
            for old in sorted(target.glob("run-*.json"))[:-SNAPSHOTS_TO_KEEP]:
                old.unlink()
    except OSError as exc:
        logger.warning("snapshot_not_written", extra={"reason": str(exc)})
