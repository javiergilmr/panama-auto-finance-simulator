"""Synthetic catalog for demos, CI and end-to-end tests. These are NOT market prices."""

import json
from pathlib import Path

from app.core.database import get_session_factory
from app.models import Vehicle
from sqlalchemy import exists, select

from pipelines.extract.parser import RawVehicle
from pipelines.runner import run_pipeline

SAMPLE_FILE = Path(__file__).parent.parent / "data" / "sample" / "synthetic_catalog.json"
PREFIX = "synthetic-"


def load_sample() -> list[RawVehicle]:
    rows = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))["vehicles"]
    return [RawVehicle(**row) for row in rows]


def seed_synthetic() -> int:
    with get_session_factory()() as db:
        if db.scalar(select(exists().where(Vehicle.source_slug.not_like(f"{PREFIX}%")))):
            raise SystemExit("Refusing to load synthetic data: this database has real vehicles.")
    return run_pipeline(trigger="seed", synthetic=load_sample())
